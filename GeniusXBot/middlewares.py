import os
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware, types
from aiogram.dispatcher.event.bases import CancelHandler
from aiogram.dispatcher.middlewares.data import MiddlewareData
from aiogram.types import TelegramObject

import database.models as models
import database.requests as req


WL_ENABLED = True if os.getenv('ENABLE_WHITELIST') == 'yes' else False
WHITELIST = list(map(int, os.getenv('WHITELIST').split(', ')))  # type: ignore
if WHITELIST is None or len(WHITELIST) == 0:
    raise RuntimeError('Bad configuration')
assert type(WHITELIST) == list and len(WHITELIST) > 0  # Убрать, если всё работает


class WhitelistFilter(BaseMiddleware):
    def __init__(self):
        BaseMiddleware.__init__(self)
    
    async def __call__(
        self,
        handler: Callable[[types.Message, Dict[str, Any]], Awaitable[Any]],
        event: types.Message,
        data: Dict[str, Any]
    ) -> Any:
        assert event.from_user is not None

        if not WL_ENABLED or (WL_ENABLED and event.from_user.id in WHITELIST):
            return await handler(event, data)
        else:
            await event.answer('Доступ запрещён ⛔️\nДанный бот предназначен исключительно для разработки и тестирования')
            await event.answer('Используйте стабильную версию - @GeniusXDonorsBot')
            raise CancelHandler


# from states import Start
# from aiogram.fsm.context import FSMContext


# class FixForExistingUsers(BaseMiddleware):
#     async def __call__(
#         self,
#         handler: Callable[[types.Message, Dict[str, Any]], Awaitable[Any]],
#         event: types.Message,
#         data: Dict[str, Any]
#     ) -> Any:
#         assert event.from_user is not None

#         user_context: FSMContext = data.get('state')  # type: ignore
#         # assert isinstance(user_context, FSMContext)  # For hints
#         context_data = await user_context.get_data()
#         if len(context_data) == 0:
#             await user_context.set_state(Start.start_1)
#         return await handler(event, data)


class MyMiddlewareData(MiddlewareData, total=False):
    # user_repo: UserRepository
    # user: User | None
    user: models.User | None


class AccessMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: MyMiddlewareData,
    ) -> Any:
        assert data.get('event_context')
        event_context = data['event_context']  # type: ignore
        # user_repo = data["user_repo"]

        assert event_context.user is not None
        # data["user"] = user_repo.get(id=event_context.user.id)
        data['user'] = await req.get_profile(event_context.user.id)
        return await handler(event, data)