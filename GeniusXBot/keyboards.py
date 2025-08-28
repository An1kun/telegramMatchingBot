from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
# from aiogram_i18n.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
# from aiogram_i18n.lazy import LazyProxy
# from aiogram.utils.i18n import gettext as tr, lazy_gettext as ltr
from i18n import _, __


def decision() -> ReplyKeyboardMarkup:
    decision = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='👍'), KeyboardButton(text='👎')],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=_('Нравится?'),
    )
    return decision


def main_menu() -> ReplyKeyboardMarkup:
    main_menu = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='1🚀'), KeyboardButton(text='2')],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=_('Выбери действие'),
    )
    return main_menu


def location_btn() -> ReplyKeyboardMarkup:
    location_btn = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=_('📍 Отправить мои координаты'), request_location=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    return location_btn


def donor_or_recipient() -> ReplyKeyboardMarkup:
    donor_or_recipient = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=_('Мужчина')), KeyboardButton(text=_('Девушка'))]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    return donor_or_recipient


def location_help() -> InlineKeyboardMarkup:
    location_help = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=_('Не получается отправить местоположение?'), callback_data='location_help')]
        ]
    )
    return location_help


def save_photos() -> ReplyKeyboardMarkup:
    save_photos = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=_('Это всё, сохранить фото'))]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    return save_photos


def languages() -> ReplyKeyboardMarkup:
    languages = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='🇬🇧 English'),
             KeyboardButton(text='🇷🇺 Русский')]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return languages


def lets_start() -> ReplyKeyboardMarkup:
    lets_start = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=_('Давай начнём 🚀'))]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    return lets_start


def start_ok(locale: str | None = None) -> ReplyKeyboardMarkup:
    if locale is not None:
        start_ok = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=_('✅ Принимаю', None, 1, locale))]
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
    else:
        start_ok = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=_('✅ Принимаю'))]
            ],
            resize_keyboard=True,
            one_time_keyboard=True,
        )
    return start_ok
