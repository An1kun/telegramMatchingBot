from aiogram.utils.i18n import I18n

from core.config import LOCALES_DIR, I18N_DOMAIN, DEFAULT_LOCALE


i18n = I18n(
    # path='/bot/locales',
    # path='C:\\Users\\kgpro\\source\\repos\\GeniusXBot\\locales',
    path=LOCALES_DIR,
    default_locale=DEFAULT_LOCALE,
    domain=I18N_DOMAIN
)
_ = i18n.gettext  # Переименовать в tr
__ = i18n.lazy_gettext  # Переименовать в ltr
