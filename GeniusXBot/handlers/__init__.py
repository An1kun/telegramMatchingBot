from aiogram import Dispatcher

from .admin import admin_router


def setup_handlers(dp: Dispatcher) -> None:
    dp.include_routers(admin_router)
