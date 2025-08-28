from __future__ import annotations
import os
from copy import copy
from typing import Sequence, List

from sqlalchemy import BigInteger, String, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine


DB_URL = os.getenv('DB_URL')
if DB_URL is None:
    raise RuntimeError('Database URL not specified')

engine = create_async_engine(url=DB_URL, echo=False, pool_recycle=3600)
async_session = async_sessionmaker(engine)


class Base(AsyncAttrs, DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    # id: Mapped[int] = mapped_column(unique=True, nullable=False, autoincrement=True)
    # Сделать внешние ключи в таблицах тоже BigInteger
    tg_id = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(40), nullable=True)
    age: Mapped[int] = mapped_column(nullable=True)
    # location: Mapped[str] = mapped_column(String(32), nullable=True)
    donor_or_recipient: Mapped[int] = mapped_column(nullable=True)
    profile_is_filled: Mapped[bool] = mapped_column(default=False, nullable=False)
    photos: Mapped[List[Photo]] = relationship(lazy='joined')
    location: Mapped[Location] = relationship(lazy='joined')
    # latitude: Mapped[float] = mapped_column(nullable=True)
    # longitude: Mapped[float] = mapped_column(nullable=True)
    need_to_reregister: Mapped[bool] = mapped_column(default=False, nullable=False)


class Photo(Base):
    __tablename__ = 'photos'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.tg_id'))
    file_id: Mapped[str] = mapped_column(String(255))


class Location(Base):
    __tablename__ = 'locations'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.tg_id'))
    latitude: Mapped[float] = mapped_column(nullable=False)
    longitude: Mapped[float] = mapped_column(nullable=False)
    short_address: Mapped[str] = mapped_column(String(100), nullable=False)
    unique_address: Mapped[str] = mapped_column(String(255), nullable=False)


class Like(Base):
    __tablename__ = 'likes'
    id: Mapped[int] = mapped_column(primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey('users.tg_id'))
    to_user_id: Mapped[int] = mapped_column(ForeignKey('users.tg_id'))
    like_or_dislike: Mapped[int] = mapped_column(nullable=False)


async def async_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
