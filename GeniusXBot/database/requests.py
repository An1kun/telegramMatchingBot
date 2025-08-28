from __future__ import annotations

import os
from typing import List, Tuple, Sequence
from math import radians

from sqlalchemy import select, update, text, func, or_, and_, exists, literal
from sqlalchemy.orm import selectinload

from database.models import async_session
from database.models import User, Photo, Location, Like


dev = True if os.getenv('DEV') == 'yes' else False
if dev:
    debug = True if os.getenv('DEBUG') == 'yes' else False
else:
    debug = False
if debug is None or dev is None:
    raise RuntimeError('Bad configuration')


async def set_user\
(tg_id: int) \
-> None:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id == tg_id))
        if not user:
            session.add(User(tg_id=tg_id))
            # session.add(User(tg_id=tg_id, profile_is_filled=False))
            await session.commit()


# Deprecated
async def fill_user_profile\
(tg_id: int, name: str, age: int, photos: list[str], location: str, donor_or_recipient: int) \
-> None:
    async with async_session() as session:
        await session.execute(
            update(User)
            .where(User.tg_id == tg_id)
            .values(name=name, age=age, location=location, donor_or_recipient=donor_or_recipient)
        )
        session.add(photos)
        await session.commit()


async def get_profile\
(tg_id: int) \
-> User | None:
    async with async_session() as session:
        profile = await session.scalar(
            select(User)
            .where(User.tg_id == tg_id)
        )

        # if profile == None:
        #     raise RuntimeError('Unable to get non-existent profile')
        
        # photos = await session.scalars(
        #     select(Photo)
        #     .where(Photo.user_id == profile.id)
        # )
        # full_profile = Profile()
        # await full_profile.add(profile)
        # await full_profile.add(list(photos))
        # print('$1')
        # print('$2')
        # return full_profile
        return profile


async def get_random_profile\
(exclude_user: User) \
-> User | None:
    # async with async_session() as session:
    #     profile = await session.scalar(text('SELECT * FROM users ORDER BY RANDOM() LIMIT 1;'))
    #     return profile
    async with async_session() as session:
        profile = await session.scalar(
            select(User)
            .where(User.tg_id != exclude_user.tg_id)
            .order_by(func.random())
            .limit(1)
            .options(selectinload(User.photos))
        )
        return profile


async def ai_find_nearest_profile_excluding_viewed\
(current_user: User,
#  use_primitive_algorithm=False
donor_or_recipient: int
)\
-> Tuple[User | None, float | None]:
    """
    Searches for the nearest user

    :param current_user: Current user
    :param donor_or_recipient: Current user is <0 - donor, 1 - recipient>
    """
    # if not use_primitive_algorithm:
    #     raise NotImplementedError
    
    # Degrees to radians
    # lat_rad = radians(current_user.latitude)
    # lon_rad = radians(current_user.longitude)
    lat_rad = radians(current_user.location.latitude)
    lon_rad = radians(current_user.location.longitude)

    # Haversine formula
    distance_formula = (
        func.acos(
            func.sin(func.radians(Location.latitude)) * func.sin(lat_rad) +
            func.cos(func.radians(Location.latitude)) * func.cos(lat_rad) *
            func.cos(func.radians(Location.longitude) - lon_rad)
        ) * 6371  # Earth radius is 6371 km
    )

    # Subquery for getting viewed users IDs
    subquery = (
        select(Like.to_user_id)
        .filter(Like.from_user_id == current_user.tg_id)
    )

    # Main query to find the nearest user
    query = (
        select(User, distance_formula.label('distance'))
        .filter(
            and_(
                User.tg_id.not_in(subquery),
                User.tg_id != current_user.tg_id,
                User.donor_or_recipient == int(not bool(donor_or_recipient))
            )  # Exclude already viewed users, current user, and users of the same type (donor/recipient)
        )
        .join(Location, User.tg_id == Location.user_id)
        .order_by(distance_formula)  # Sort by distance
        .limit(1)  # The nearest user
    )

    async with async_session() as session:
        result = (await session.execute(query)).first()

    if result:
        nearest_user, distance = result
        if debug:
            print(f"Ближайший пользователь: {nearest_user}, Расстояние: {distance:.2f} км", flush=True)
        return nearest_user, distance
    else:
        return None, None


async def save_user(user: User) -> None:
    async with async_session() as session:
        existing_user = await session.scalar(select(User).where(User.tg_id == user.tg_id))
        if existing_user == None:
            session.add(user)
            session.add(user.location)
            session.add_all(user.photos)
        else:
            user_attrs = user.__dict__.copy()
            user_attrs.pop('_sa_instance_state', None)
            user_attrs.pop('photos', None)
            user_attrs.pop('location', None)
            if debug:
                print(user_attrs, flush=True)
            await session.execute(
                update(User)
                .where(User.tg_id==user.tg_id)
                .values(**user_attrs)
            )
            # Обновляем связанные фотографии
            # Удаляем старые фотографии
            await session.execute(
                text('DELETE FROM photos WHERE user_id = :user_id'),
                {'user_id': existing_user.tg_id}
            )
            # Удаляем старую геопозицию
            await session.execute(
                text('DELETE FROM locations WHERE user_id = :user_id'),
                {'user_id': existing_user.tg_id}
            )
            # Добавляем новую геопозицию
            session.add(user.location)
            # Добавляем новые фотографии
            session.add_all([Photo(user_id=existing_user.tg_id, file_id=photo.file_id) for photo in user.photos])
        await session.commit()


async def is_profile_filled(user_id: int) -> bool:
    async with async_session() as session:
        is_profile_filled = await session.scalar(
            select(User.profile_is_filled)
            .where(User.tg_id == user_id)
        )
        if is_profile_filled == None:
            is_profile_filled = False
        return is_profile_filled


async def save_like(tg_id_1: int, tg_id_2: int, like_or_dislike: int) -> None:
    """
    Puts like into database

    :param tg_id_1: The one who liked
    :param tg_id_2: The one who is liked
    :param like_or_dislike: Like (0) or dislike (1)
    """
    async with async_session() as session:
        session.add(Like(from_user_id=tg_id_1, to_user_id=tg_id_2, like_or_dislike=like_or_dislike))
        await session.commit()


async def get_all_profiles():
    async with async_session() as session:
        profiles = await session.scalars(
            select(User)
            .where(User.profile_is_filled == True)
            .options(selectinload(User.photos))
        )
        return profiles


async def debug__add_photo(photo: Photo) -> None:
    async with async_session() as session:
        session.add(photo)
        await session.commit()
