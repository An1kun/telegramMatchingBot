from __future__ import annotations
import asyncio

from dotenv import load_dotenv
load_dotenv()

from aiogram import Bot, Dispatcher, types, F
from aiogram.dispatcher.event.bases import CancelHandler
from aiogram.filters import CommandStart, Command, StateFilter, CommandObject, MagicData
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.context import FSMContext
from aiogram.enums import ParseMode
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, \
    InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from aiogram.methods import SetMyCommands
# from aiogram.utils.i18n import gettext as tr, lazy_gettext as ltr, I18n
from i18n import _, __
# from aiogram.utils.i18n.middleware import FSMI18nMiddleware
from i18n_middleware import i18n_middleware
# from aiogram_i18n import I18nMiddleware
# from aiogram_i18n.cores import GNUTextCore

import database.requests as req
from database.models import async_session, async_main as db_async_main
from database.models import User, Photo, Location, Like
from core.config import *
from core.logging import logger
from utils import MessageWrapper
import middlewares as mw
from blacklist_middleware import BlacklistMiddleware
import keyboards as kb
import geolocation
from states import *


if BOT_TOKEN is None:
    raise RuntimeError('Bot token not specified')
if REDIS_URL is None:
    raise RuntimeError('Redis URL not specified')


bot = Bot(BOT_TOKEN)
storage = RedisStorage.from_url(REDIS_URL)
dp = Dispatcher(storage=storage)
# i18n = I18n(path="locales", default_locale="ru", domain="messages")
# i18n_middleware = FSMI18nMiddleware(i18n, key='locale')
# i18n_middleware = I18nMiddleware(
#     core=GNUTextCore(
#         path='locales/{locale}/LC_MESSAGES'
#     ),
#     default_locale='ru'
# )
# I18N_STATIC = (None, 1)

### MISC ###
async def send_main_menu(message: types.Message, state: FSMContext):
    locale = await state.get_value('locale')
    menu_text = '\
%s\n\
%s\n\
' % (
    _('1. Смотреть анкеты', None, 1, locale),
    _('2. Заполнить анкету заново', None, 1, locale)
)
    await message.answer(menu_text, reply_markup=kb.main_menu())
    await state.set_state(MainMenu.choice)

### MISC END ###
### INTERACTIONS ###

async def like(tg_id_1: int, tg_id_2: int) -> None:
    '''
    :param tg_id_1: The one who liked
    :param tg_id_2: The one who is liked
    '''
    await req.save_like(tg_id_1, tg_id_2, 0)

    # user_2_context = FSMContext(bot=bot, chat_id=recipient_chat, user_id=recipient_user)

    # storage_key = StorageKey(bot_id=bot.id, chat_id=tg_id_2, user_id=tg_id_2)
    # user_2_context = FSMContext(storage=storage, key=storage_key)

    storage_key = StorageKey(
        bot_id=bot.id, chat_id=tg_id_2, user_id=tg_id_2
    )
    user2_state = FSMContext(storage=storage, key=storage_key)

    user2_locale = await user2_state.get_value('locale')
    # user2_is_idle = await user2_state.get_value('is_idle')
    user2_is_idle = await user2_state.get_state() == None
    if (user2_is_idle):
        likes = await user2_state.get_value('sympathy_requests')
        assert type(likes) is dict
        likes[tg_id_1] = None
        await user2_state.update_data(sympathy_requests=likes)

        await user2_state.set_state(show_liker_or_not)

        await bot.send_message(tg_id_2,
            '''%s
            
            %s
            %s''' % (
                _('Ты понравился 1 человеку, показать его?', None, 1, user2_locale),
                _('1. Показать.', None, 1, user2_locale),
                _('2. Не хочу больше никого смотреть.', None, 1, user2_locale)
            ),
            reply_markup=kb.decision()
        )
    else:
        # await candidate_state.update_data(partner_tg_id=message.from_user.id)
        likes = await user2_state.get_value('sympathy_requests')
        assert type(likes) is dict
        likes[tg_id_1] = None
        await user2_state.update_data(sympathy_requests=likes)
        await bot.send_message(
            tg_id_2,
            '%s'
            '%s' % (
                _('Кому-то понравилась твоя анкета!', None, 1, locale=user2_locale),
                _('Заканчивай с вопросом выше и посмотрим кто это', None, 1, locale=user2_locale)
            )
        )

    # current_state = await user_2_context.get_state()
    # await user_2_context.update_data()
    # await user_2_context.set_state()


async def dislike(tg_id_1: int, tg_id_2: int) -> None:
    '''
    :param tg_id_1: The one who disliked
    :param tg_id_2: The one who is disliked
    '''
    await req.save_like(tg_id_1, tg_id_2, 1)

### INTERACTIONS END ###
### HANDLERS ###

@dp.message(Command('backup_profiles'))
async def backup_profiles(message: types.Message, state: FSMContext):
    return
    await message.answer('Отсылаю вам все профили...')
    profiles = await req.get_all_profiles()  # (!!) Может вызвать нехватку памяти. Переделать
    for profile in profiles:
        try:
            profile_text = '[{4}] {0}, {1}, 📍{2} - {3}'\
                .format(
                    profile.name, profile.age,
                    profile.location.short_address,
                    ('Мужчина' if profile.donor_or_recipient == 0 else 'Девушка'),
                    profile.tg_id
                )
            
            media_group = [types.InputMediaPhoto(media=photo.file_id) for photo in profile.photos]
            media_group[0].caption = profile_text
            await message.answer_media_group(
                media_group  # type: ignore
            )
        except:
            pass


@dp.message(CommandStart())
# Перехват "утерянных" [из БД] пользователей
@dp.message(MagicData(~F['user']))
# Перехват пользователей, которые помечены для перерегистрации
@dp.message(MagicData(F['user'].need_to_reregister), ~StateFilter(Start, Reg))
async def start_1(message: types.Message, state: FSMContext):
    if message.from_user == None:
        raise RuntimeError()
    # В этом месте надо не ставить 0, а получать это из БД (таблица Users)
    # await context.update_data(sympathy_request=0)
    if DEV:
        logger.info(f'Dev mode: ON | Debug: {"ON" if DEBUG else "OFF"}')
    await state.update_data(sympathy_requests=dict())
    await req.set_user(message.from_user.id)
    # await message.answer('Привет!', reply_markup=types.ReplyKeyboardRemove())
    # await state.set_state(Start.start_2)
    await message.answer(
'''
Hi, good to see you 🤗

Here you can find a sperm donor or a co-parent or you can become a donor yourself, a biological father of beautiful babies!
--------------------------------
Привет, рад тебя видеть 🤗

Здесь ты можешь найти донора спермы или сородителя либо сам можешь стать донором, биологическим отцом прекрасных малышей!
''',
        # reply_markup=kb.lets_start()  # Переместить в хендлер для Start.choose_language
    )
    await asyncio.sleep(1)
#     await state.set_state(Start.choose_language)
#     await message.answer(
# '''
# Choose your language 👇
# ----------------
# Выбери свой язык 👇
# ''',
#         reply_markup=kb.languages()
#     )
    await language(message, state)


@dp.message(Command('language'))
async def language(message: types.Message, state: FSMContext) -> None:
    if message.from_user == None:
        raise RuntimeError()
    if message.text.startswith('/language'):
        await state.set_state(Language.choose_language)
    else:
        await state.set_state(Start.choose_language)
    await message.answer(
'''
Choose your language 👇
--------------------------------
Выбери свой язык 👇
''',
        reply_markup=kb.languages()
    )


@dp.message(Start.choose_language)
@dp.message(Language.choose_language)
async def choose_language(message: types.Message, state: FSMContext) -> None:
    if message.from_user == None:
        raise RuntimeError()
    if 'english' in message.text.lower():
        await state.update_data(locale='en')
    elif 'русский' in message.text.lower():
        await state.update_data(locale='ru')
    else:
        await message.answer(
            'No such option 🫤. Please select your language by clicking '
            'the button below...\n'
            '--------------------------------\n'
            'Нет такого варианта ответа 🫤. Выбери свой язык, нажав одну из кнопок '
            'ниже...',
            parse_mode=ParseMode.HTML,
            reply_markup=kb.languages()
        )
        return
    current_state = await state.get_state()
    if current_state == Start.choose_language:
        await start_2(message, state)
    elif current_state == Language.choose_language:
        await state.set_state(None)
        await send_main_menu(message, state)


# @dp.message(MagicData(F['user'].need_to_reregister))
# async def reregister_profile(message: types.Message, state: FSMContext):
#     await message.answer('Re-register')


@dp.message(Start.start_2)
async def start_2(message: types.Message, state: FSMContext):
    if message.from_user == None:
        raise RuntimeError()
    link = 'https://drive.google.com/file/d/1MLxgFZyFoKECXgXmwEXYHqEWrsUNCn4P/view?usp=sharing'
    locale = await state.get_value('locale')
    # if message.text == _('Давай начнём 🚀'):
    if True:
        await state.set_state(Start.start_3)
        await message.answer(
            _('Используя бот, ты принимаешь <a href="{link}">пользовательское соглашение и политику конфиденциальности</a>', None, 1, locale)
            .format(link=link),
            parse_mode=ParseMode.HTML,
            reply_markup=kb.start_ok(locale)
        )
    else:
        await message.answer(MessageWrapper.info(_('Воспользуйся кнопками')))


@dp.message(Start.start_3)
async def start_3(message: types.Message, state: FSMContext):
    if message.from_user == None:
        raise RuntimeError()
    if message.text == _('✅ Принимаю'):
        await state.set_state(None)
        await message.answer(
            _('Итак, для начала необходимо заполнить анкету'),
            parse_mode=ParseMode.HTML,
            reply_markup=kb.ReplyKeyboardRemove()
        )
        await asyncio.sleep(1)
        await reg_1(message, state)
    else:
        await message.answer(MessageWrapper.info(_('Нет такого варианта ответа')), reply_markup=kb.start_ok())


@dp.message(Command('lang_ru'))
async def lang_ru(message: types.Message, state: FSMContext):
    await state.update_data(locale='ru')
    await message.answer('Locale is set to Russian')


@dp.message(Command('lang_en'))
async def lang_ru(message: types.Message, state: FSMContext):
    await state.update_data(locale='en')
    await message.answer('Locale is set to English')


@dp.message(Command('reg'))
@dp.message(MainMenu.choice, F.text=='2')
async def reg_1(message: types.Message, state: FSMContext):
    if message.from_user == None:  # Заменить на assert
        raise RuntimeError()
    await state.update_data(tg_id=message.from_user.id)
    await state.set_state(Reg.name)
    await message.answer(
        _('Пожалуйста, введи своё имя'),
        reply_markup=types.ReplyKeyboardRemove()
    )


@dp.message(Reg.name)
async def reg_2(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Reg.age)
    await message.answer(_('Пожалуйста, введи свой возраст'))


@dp.message(Reg.age)
async def reg_3_1(message: types.Message, state: FSMContext):
    if message.text == None or (type(message.text) is str and not message.text.isdigit()):
        await message.answer(_('Ошибка. Укажи возраст'))
        # raise RuntimeError()  # Вероятно, что вызов исключения сбрасывает state. Можно попробовать заменить на простой return.
        return
    age = int(message.text)
    if age < 18:
        await message.answer(_('К сожалению, анкету можно создать только с 18-ти лет'))
        # await state.clear()  # Переделать на очищение конкретных полей
        await state.update_data(tg_id=None, name=None)
        await state.set_state(None)
        return
    await state.update_data(age=message.text)
    await state.set_state(Reg.photos)
    await state.update_data(photos=[])
    await message.answer(_('Пожалуйста, загрузи свою фотографию (до 3-х штук)'))


@dp.message(Reg.photos)
async def reg_4(message: types.Message, state: FSMContext):
    assert message.from_user is not None
    photos = await state.get_value('photos')
    assert photos is not None

    if message.text == _('Это всё, сохранить фото') \
    and (len(photos) > 0) or len(photos) >= 3:
        pass
    elif message.photo == None:
        await message.answer(_('Пришли фото'))
        return
    else:
        photos.append(message.photo[-1].file_id)
        await state.update_data(photos=photos[:3])
        if len(photos) < 3:
            await message.answer(_('Фото добавлено – {count} из 3. Ещё одно?').format(count=len(photos)), reply_markup=kb.save_photos())
            return
        else:
            await message.answer(_('Фото добавлено – {count} из 3.').format(count=len(photos)))

    # await state.update_data(photos=[message.photo[-1].file_id,])
    # photos.append(message.photo[-1].file_id)
    # await state.update_data(photos=photos)
    # await message.answer(f'Фото добавлено - {len(photos)} из 3. Ещё одно?')
    # await state.set_state(Reg.location)
    # await message.answer('ㅤ', reply_markup=kb.location_help)
    # await message.answer(
    #     'А теперь отправь свою геопозицию (Кнопка "📎", затем "Геопозиция")',
    #     reply_markup=kb.location_btn
    # )
    await state.set_state(Reg.location)
    await message.answer('ㅤ', reply_markup=kb.location_help())
    await message.answer(
        _('Пожалуйста, отправь свою геопозицию (кнопка "📎", затем "Геопозиция")'),
        reply_markup=kb.location_btn()
    )


@dp.callback_query(F.data == 'location_help')
async def handle_location_help(callback_query: types.CallbackQuery):
    assert callback_query.bot != None
    # Примечание: если ты используешь Telegram для ПК, тогда ты можешь отправить своё местоположение с помощью 
    # await callback_query.answer('Примечание: если ты используешь Telegram для ПК, тогда ты можешь отправить своё местоположение с помощью ')
    await callback_query.bot.send_photo(
        chat_id=callback_query.from_user.id,
        photo=types.FSInputFile(PROJECT_ROOT + '/GeniusXBot/static/img/location_help.jpg'),
        caption=_('Если ты используешь Telegram для ПК, тогда ты можешь отправить своё местоположение с помощью кнопки 📎'),
    )
    await callback_query.answer()  # Чтобы Telegram понимал, что бот ответил на запрос


# Текстовое обозначение местоположения временно отключено, т.к. сейчас нет на это времени
# @dp.message(Reg.location, F.text)
# async def reg_5_a(message: types.Message, state: FSMContext):
#     if debug:
#         await message.answer('handler: reg_5_a')
#     await state.update_data(location=message.text)
#     await state.set_state(Reg.donor_or_recipient)
#     await message.answer('Ты донор или реципиент?')


@dp.message(StateFilter(Reg.location), F.location)
async def reg_5_b(message: types.Message, state: FSMContext):
    assert message.location != None
    await state.update_data(latitude = message.location.latitude,
                            longitude = message.location.longitude)
    await state.set_state(Reg.donor_or_recipient)
    await message.answer(_('Пожалуйста, укажи свой пол'), reply_markup=kb.donor_or_recipient())


@dp.message(Reg.donor_or_recipient)
async def reg_6(message: types.Message, state: FSMContext):
    assert message.from_user is not None
    assert message.text is not None

    message_text = message.text.lower()
    donor_or_recipient = 0 if message_text == _('мужчина') else (1 if message_text == _('девушка') else None)
    if donor_or_recipient == None:
        await message.answer(_('⚠️ Ошибка. Воспользуйся кнопками'))
        return
    await state.update_data(donor_or_recipient=donor_or_recipient)
    data = await state.get_data()
    # await state.clear()
    # Очищение контекста пользователя от данных текущей формы
    # await state.update_data(tg_id=None, name=None, age=None, photos=None, location=None,
    #                         donor_or_recipient=None)
    keys = {'tg_id', 'name', 'age', 'photos', 'location', 'latitude', 'longitude',
            'donor_or_recipient'}
    clean_context = data.copy()
    for key in keys:
        clean_context.pop(key, None)
    await state.set_state(None)
    await state.set_data(clean_context)
    # Сохраняем анкету в БД
    # _
    # Deprecated
    # await req.fill_user_profile(
    #     message.from_user.id, data['name'], data['age'],
    #     data['photos'], data['location'], data['donor_or_recipient']
    # )
    # _
    # user = User(**data) # Ошибка, т.к. data[photos] это список строк, а не экземпляров класса Photo
    photos = [Photo(file_id=file_id) for file_id in data['photos']]
    short_address = await geolocation.get_address_by_coords(data['latitude'],
        data['longitude'], unique=False
    )
    large_address = await geolocation.get_address_by_coords(data['latitude'],
        data['longitude'], unique=True
    )
    user = User(
        tg_id=data['tg_id'], name=data['name'], age=data['age'],
        donor_or_recipient=data['donor_or_recipient'],
        need_to_reregister=False,
    )
    user.photos = photos
    user.location = Location(
        user_id=data['tg_id'], latitude=data['latitude'], longitude=data['longitude'],
        short_address=short_address, unique_address=large_address
    )
    user.profile_is_filled = True
    await req.save_user(user)
    # await message.answer('Анкета создана!', reply_markup=types.ReplyKeyboardRemove())
    await message.answer(
        _('Так выглядит твоя анкета:'),
        reply_markup=types.ReplyKeyboardRemove()
    )
    user = await req.get_profile(message.from_user.id)
    assert user != None
    profile_text = \
f'''\
{user.name}, {user.age}, 📍{user.location.short_address} - \
{(_('Мужчина') if user.donor_or_recipient == 0 else _('Девушка'))}
'''
    media_group = [types.InputMediaPhoto(media=photo.file_id) for photo in photos]
    media_group[0].caption = profile_text
    await message.answer_media_group(
        media_group  # type: ignore
        # [types.InputMediaPhoto(media=photo) for photo in photos]
        # [types.InputMediaPhoto(media=photos[0], caption='text'),
        # types.InputMediaPhoto(media=photos[1])],
    )
    await state.set_state(MainMenu.choice)
    await send_main_menu(message, state)
    if DEV:
        assert await req.is_profile_filled(user.tg_id)
        assert message.from_user != None
        assert await req.is_profile_filled(message.from_user.id)
    logger.debug(str(data))


@dp.message(Command('search'))
@dp.message(MainMenu.choice, F.text=='1')
@dp.message(MainMenu.choice, F.text=='1🚀')
async def search(message: types.Message, state: FSMContext):
    assert message.from_user != None

    # current_user = await req.get_profile(message.from_user.id)
    # if current_user == None or not \
    #     await req.is_profile_filled(message.from_user.id):
    if not await req.is_profile_filled(message.from_user.id):
        await message.answer(
            _('💁ℹ️ Для начала заполни анкету'),
            reply_markup=types.ReplyKeyboardRemove()
        )
        return
    
    current_user = await req.get_profile(message.from_user.id)
    assert current_user != None
    # 1. Достать случайную анкету из БД
    # random_profile = await req.get_random_profile(current_user)
    nearest_user, distance = await req.ai_find_nearest_profile_excluding_viewed(
        current_user,
        current_user.donor_or_recipient
    )
    if nearest_user == None or distance == None:
        # await message.answer('К сожалению, подходящих анкет не найдено 😢')
        await state.set_state(None)
        await message.answer(
            _('Нет доступных анкет или ты уже всё посмотрел'),
            reply_markup=types.ReplyKeyboardRemove()
        )
        return
    
    # 2. Отправить пользователю профиль потенциального партнёра
    # await message.answer(str(random_profile))
    # 2. Подготовка ответа и отправка
#     profile_text = \
# f'''\
# {random_profile.name}, {random_profile.age}, {random_profile.location}, {random_profile.donor_or_recipient}
# '''
    await state.update_data(candidate_tg_id=nearest_user.tg_id)
    profile_text = '{0}, {1}, 📍{2:.1f} {3} - {4}'\
    .format(
        nearest_user.name, nearest_user.age, distance, _('км'),
        (_('Мужчина') if nearest_user.donor_or_recipient == 0 else _('Девушка'))
    )
    # await message.answer_photo(nearest_user.photos[0].file_id, profile_text,
    #                            reply_markup=kb.decision)
    media_group = [types.InputMediaPhoto(media=photo.file_id) for photo in nearest_user.photos]
    media_group[0].caption = profile_text
    await message.answer('✨🔍', reply_markup=kb.decision())
    await message.answer_media_group(
        media_group  # type: ignore
    )
    # 3. Установить пользователю стадию "ожидание принятия решения от пользователя"
    await state.set_state(Search.pending_decision)


# Дать функции нормальное имя
async def ssss(message: types.Message, state: FSMContext):
    likes = await state.get_value('sympathy_requests')
    assert type(likes) is dict
    if len(likes) > 0:
        for key in likes:
            # storage_key = StorageKey(
            #     bot_id=bot.id, chat_id=candidate_tg_id, user_id=candidate_tg_id
            # )
            # candidate_state = FSMContext(storage=storage, key=storage_key)
            # await candidate_state.update_data(partner_tg_id=message.from_user.id)
            # await candidate_state.set_state(test_3_likee)
            await state.update_data(partner_tg_id=key)
            await state.set_state(test_3_likee)

            candidate_profile = await req.get_profile(key)
            assert candidate_profile != None
            profile_text = '{0}, {1}, 📍{2} - {3}'\
            .format(
                candidate_profile.name, candidate_profile.age,
                candidate_profile.location.short_address,
                (_('Мужчина') if candidate_profile.donor_or_recipient == 0 else _('Девушка'))
            )
            # await message.answer_photo(candidate_profile.photos[0].file_id, profile_text,
            #                         reply_markup=kb.decision)
            media_group = [types.InputMediaPhoto(media=photo.file_id) for photo in candidate_profile.photos]
            media_group[0].caption = profile_text
            await message.answer('✨🔍', reply_markup=kb.decision())
            await message.answer_media_group(
                media_group  # type: ignore
            )

            # await message.answer()

            # break нужен, чтобы цикл завершился после обработки первой же симпатии.
            # После тестов надо этот break убрать, чтобы обработались все симпатии подряд.
            break
    else:
        # pass
        await search(message, state)
        # Вызвать тут search, чтобы пользователь получил следующую анкету
        #
        # Раскомментировать, когда будет готов handler для Menu.main_menu
        # await context.set_state(Menu.main_menu)


@dp.message(test_3_likee)
async def test_301(message: types.Message, state: FSMContext):
    assert message.from_user != None
    logger.debug('handler: test_301')

    #!1 last_state = await state.get_value('last_state')
    #!1 await state.set_state()
    #!1 await message.answer(f'Ваше состояние изменено на {next_state}')
    # partner_tg_id = await state.get_value('partner_tg_id')
    likes = await state.get_value('sympathy_requests')
    assert type(likes) is dict
    candidate_tg_id = list(likes.keys())[0]
    likes.pop(candidate_tg_id)
    await state.update_data(sympathy_requests=likes)
    this_user_url = f'tg://user?id={message.from_user.id}'
    candidate_url = f'tg://user?id={candidate_tg_id}'
    if message.text == '👍':
        this_user = await req.get_profile(message.from_user.id)
        assert this_user is not None
        other_user = await req.get_profile(candidate_tg_id)
        assert other_user is not None
        await message.answer(
            _('Начинайте общаться: <a href="{candidate_url}">{other_user_name}</a>').format(
                candidate_url=candidate_url,
                other_user_name=other_user.name
            ),
            parse_mode=ParseMode.HTML,
            reply_markup=types.ReplyKeyboardRemove()
        )
        other_user_state = FSMContext(storage=storage, key=StorageKey(
            bot_id=bot.id, chat_id=candidate_tg_id, user_id=candidate_tg_id
        ))
        other_user_locale = await other_user_state.get_value('locale')
        await bot.send_message(
            candidate_tg_id,
            _(
                'Взаимная симпатия! Начинайте общаться: <a href="{this_user_url}">{this_user_name}</a>',
                None, 1, locale=other_user_locale
            ).format(
                this_user_url=this_user_url,
                this_user_name=this_user.name
            ),
            parse_mode=ParseMode.HTML,
            reply_markup=types.ReplyKeyboardRemove()
        )
    elif message.text == '👎':
        await message.answer(
            _('Его лайк отклонён'),
            reply_markup=types.ReplyKeyboardRemove()
        )
    await state.set_state(None)


@dp.message(Search.pending_decision, F.text == '👍')
async def decision_like(message: types.Message, state: FSMContext):
    assert message.from_user != None

    await state.set_state(None)
    candidate_tg_id = await state.get_value('candidate_tg_id')
    assert candidate_tg_id != None  # Заменить на assert type(candidate_tg_id) is int
    await like(message.from_user.id, candidate_tg_id)
    await message.answer(
        _('Ты лайкнул анкету'),
        reply_markup=types.ReplyKeyboardRemove()
    )
    
    await ssss(message, state)


@dp.message(Search.pending_decision, F.text == '👎')
async def decision_dislike(message: types.Message, state: FSMContext):
    # raise NotImplementedError
    assert message.from_user != None

    await state.set_state(None)
    candidate_tg_id = await state.get_value('candidate_tg_id')
    assert candidate_tg_id != None
    await dislike(message.from_user.id, candidate_tg_id)
    await message.answer(
        _('Ты дизлайкнул анкету'),
        reply_markup=types.ReplyKeyboardRemove()
    )

    # likes = await state.get_value('sympathy_requests')
    # assert type(likes) is dict
    # if len(likes) > 0:
    #     await state.set_state(test_3_likee)
    # else:
    #     pass
    #     # Раскомментировать, когда будет готов handler для Menu.main_menu
    #     # await context.set_state(Menu.main_menu)
    await ssss(message, state)


@dp.message(Command('my_profile'))
async def my_profile(message: types.Message, state: FSMContext):
    if message.from_user == None:
        raise RuntimeError()
    if not await req.is_profile_filled(message.from_user.id):
        await message.answer(_('💁ℹ️ У тебя ещё нет анкеты'))
        return
    
    user = await req.get_profile(message.from_user.id)
    assert user != None
    profile_text = \
f'''\
{user.name}, {user.age}, 📍{user.location.short_address} - \
{(_('Мужчина') if user.donor_or_recipient == 0 else _('Девушка'))}
'''
    # await message.answer_photo(user.photos[0].file_id, profile_text)
    media_group = [types.InputMediaPhoto(media=photo.file_id) for photo in user.photos]
    media_group[0].caption = profile_text
    await message.answer_media_group(media_group)  # type: ignore
    await send_main_menu(message, state)


# Раздел с правовой информацией:
# * Лицензионное соглашение
# * Пользовательское соглашение
# * Соглашение о конфиденциальности
@dp.message(Command('legal'))
async def legal_notice(message: types.Message, state: FSMContext):
    # await message.answer_document(
    #     types.FSInputFile(
    #         CWD + '/documents/license_agreement.pdf',
    #         filename='Лицензионное соглашение.pdf'
    #     )
    # )
    # await message.answer_document(
    #     types.FSInputFile(
    #         CWD + '/documents/user_agreement.pdf',
    #         filename='Пользовательское соглашение.pdf'
    #     )
    # )
    # await message.answer_document(
    #     types.FSInputFile(
    #         CWD + '/documents/privacy_agreement.pdf',
    #         filename='Соглашение о конфиденциальности.pdf'
    #     )
    # )
    #
    # for filename in LEGAL_DOCS:
    #     await message.answer_document(
    #         types.FSInputFile(
    #             CWD + '/documents/' + filename,
    #             filename=filename
    #         )
    #     )
    #
    # Вариант №1
    # for hyperlink in LEGAL_DOCS:
    #     assert hyperlink is not None
    #     markup = kb.gdrive_link
    #     markup.inline_keyboard[0][0].url = hyperlink.url
    #     markup.inline_keyboard[0][0].text = 'Открыть'
    #     await message.answer(hyperlink.caption, reply_markup=markup)
    #
    # Вариант №2
    n_links = len(LEGAL_DOCS)
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=link.caption, url=link.url)] for link in LEGAL_DOCS
        ]
    )
    await message.answer(_('Правовые документы'), reply_markup=markup)


@dp.message(show_liker_or_not, F.text.contains('1') | F.text.contains('👍'))
async def show_liker(message: types.Message, state: FSMContext):
    await message.answer('☺️')
    await ssss(message, state)


@dp.message(show_liker_or_not, F.text.contains('2') | F.text.contains('👎'))
async def dont_show_liker(message: types.Message, state: FSMContext):
    await state.set_state(None)
    await message.answer('😔', reply_markup=types.ReplyKeyboardRemove())


#### DEFAULT HANDLERS FOR STATES ####
@dp.message(MainMenu.choice)
async def wrong_main_menu_option(message: types.Message, state: FSMContext):
    await message.answer(_('Нет такого варианта ответа'), reply_markup=kb.main_menu())
#### END ####


if DEV:
    @dp.message(Command('dev__add_photo'))
    async def dev__add_photo__start(message: types.Message, state: FSMContext):
        if message.from_user == None:
            raise RuntimeError()
        await state.set_state(Dev__Add_Photo.user_id)
        await message.answer('User ID:')


    @dp.message(Dev__Add_Photo.user_id)
    async def dev__add_photo__user_id(message: types.Message, state: FSMContext):
        if message.from_user == None or message.text == None:
            await message.answer('Ошибка')
            return
        await state.update_data(user_id=message.text)
        await state.set_state(Dev__Add_Photo.photo)
        await message.answer('Photo:')


    @dp.message(Dev__Add_Photo.photo)
    async def dev__add_photo__photo(message: types.Message, state: FSMContext):
        if message.from_user == None or message.photo == None:
            await message.answer('Ошибка')
            raise RuntimeError()
        await state.update_data(photo=message.photo[-1].file_id)
        data = await state.get_data()
        # await state.clear()
        await state.update_data(user_id=None, photo=None)
        await state.set_state(None)
        photo = Photo(user_id=data['user_id'], file_id=data['photo'])
        await req.debug__add_photo(photo)
        await message.answer('The photo has been uploaded')


    @dp.message(Command('dev__add_many_photos'))
    async def dev__add_many_photos(message: types.Message, state: FSMContext):
        if message.from_user == None or message.text == None or message.photo == None:
            await message.answer('Ошибка. Синтаксис команды:\n\
                /debug__add_many_photos <id_begin> <id_end>\n\
                К команде должны быть приложены фотографии.')
            return
        async with async_session() as session:
            for photo in message.photo:
                pass

### HANDLERS END ###


async def main():
    russianCommands = SetMyCommands(commands=[
        BotCommand(command='reg', description='📝 Создать анкету'),
        BotCommand(command='my_profile', description='👤 Моя анкета'),
        BotCommand(command='search', description='👀 Смотреть анкеты'),
        BotCommand(command='language', description='🌍 Язык'),
        BotCommand(command='legal', description='📄 Правовые документы'),
    ])
    englishCommands = SetMyCommands(commands=[
        BotCommand(command='reg', description='📝 Create a Profile'),
        BotCommand(command='my_profile', description='👤 My Profile'),
        BotCommand(command='search', description='👀 View Profiles'),
        BotCommand(command='language', description='🌍 Language'),
        BotCommand(command='legal', description='📄 Legal Documents'),
    ])
    # Use englishCommands.model_copy() for copying
    # # # # # # # # # # # # # # # # # # # # #
    # englishCommands.__setattr__           #
    # englishCommands.__fields_set__        #
    # englishCommands._copy_and_set_values  #
    # englishCommands.model_copy            #
    # # # # # # # # # # # # # # # # # # # # #

    # Commands for other languages
    await bot(englishCommands)
    # Commands just for English users
    # await bot.set_my_commands(
    #     [
    #         BotCommand(command='reg', description='📝 '),
    #         BotCommand(command='my_profile', description='👤 '),
    #         BotCommand(command='search', description='👀 '),
    #         BotCommand(command='language', description='🌍 Language'),
    #         BotCommand(command='legal', description='📄 Legal documents'),
    #     ],
    #     language_code='en'
    # )
    await bot(englishCommands.model_copy(update=dict(language_code='en')))
    # Commands just for Russian users
    await bot(russianCommands.model_copy(update=dict(language_code='ru')))
    # Commands just for Belarusian users
    await bot(russianCommands.model_copy(update=dict(language_code='be')))
    # Commands just for Ukrainian users
    await bot(russianCommands.model_copy(update=dict(language_code='uk')))
    # Commands just for Kazakh users
    await bot(russianCommands.model_copy(update=dict(language_code='kk')))
    await bot.set_my_description(description='👋🧬🤝🤰👶🎉')

    dp.message.middleware(mw.WhitelistFilter())
    dp.message.outer_middleware(BlacklistMiddleware())
    dp.message.outer_middleware(mw.AccessMiddleware())

    class LogUpdatesMiddleware:
        async def __call__(self, handler, event, data):
            update: types.Update = event
            logger.info(f'Received update: {update}')
            return await handler(event, data)
    
    dp.update.middleware(LogUpdatesMiddleware())
    
    i18n_middleware.setup(dp)
    await db_async_main()  # Инициализация БД

    TEST = False
    if TEST:
        from datetime import datetime
        fake_message = types.Message(
            message_id=1,
            from_user=types.User(id=1158268509, is_bot=False, first_name='Kirill'),
            chat=types.Chat(id=1158268509, type='private'),
            date=datetime.now(),
            text='/my_profile'
        )
        fake_update = types.Update(update_id=1, message=fake_message)
        await dp._process_update(bot, fake_update)
    else:
        await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        logger.info('Starting the bot...')
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info('Interrupted')
