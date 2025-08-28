from aiogram.types import Update
from aiogram.utils.i18n import I18nMiddleware, FSMI18nMiddleware

from i18n import i18n


# class MyI18nMiddleware(I18nMiddleware):
#     async def get_locale(self, event: Update, data: dict) -> str:
#         user = data.get('user')
#         return user.language if user else await super().get_locale(event, data)
#         # return await super().get_locale(event, data)

# i18n_middleware = MyI18nMiddleware(i18n)

i18n_middleware = FSMI18nMiddleware(i18n)
