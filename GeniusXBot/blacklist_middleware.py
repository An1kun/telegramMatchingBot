import os
from typing import Callable, Dict, Any, Awaitable

from aiogram import BaseMiddleware, types
from aiogram.dispatcher.event.bases import CancelHandler

from core.config import ENABLE_BLACKLIST as BL_ON, BLACKLIST
from core.logging import logger


class BlacklistMiddleware(BaseMiddleware):
    def __init__(self):
        BaseMiddleware.__init__(self)
    
    async def __call__(
        self,
        handler: Callable[[types.Message, Dict[str, Any]], Awaitable[Any]],
        event: types.Message,
        data: Dict[str, Any]
    ) -> Any:
        assert event.from_user is not None

        blacklisted = BL_ON and event.from_user.id in BLACKLIST
        if blacklisted:
            logger.info(f'Blacklisted user (ID: {event.from_user.id}) sent'
                        ' a message to the bot')
            # Just don't say anything to this user
            raise CancelHandler
        else:
            return await handler(event, data)
