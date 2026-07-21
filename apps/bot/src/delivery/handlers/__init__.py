"""Handler registration."""

from aiogram import Dispatcher

from di.container import Container
from delivery.handlers.callbacks.deck import router as deck_callbacks_router
from delivery.handlers.callbacks.delete import router as delete_callbacks_router
from delivery.handlers.callbacks.game import router as game_callbacks_router
from delivery.handlers.callbacks.menu import router as menu_callbacks_router
from delivery.handlers.callbacks.quiz import router as quiz_callbacks_router
from delivery.handlers.callbacks.settings import router as settings_callbacks_router
from delivery.handlers.callbacks.study import router as study_callbacks_router
from delivery.handlers.commands.ai import router as ai_router
from delivery.handlers.commands.cancel import router as cancel_router
from delivery.handlers.commands.dontknow import router as dontknow_router
from delivery.handlers.commands.help import router as help_router
from delivery.handlers.commands.menu import router as menu_router
from delivery.handlers.commands.reminder import router as reminder_router
from delivery.handlers.commands.start import router as start_router
from delivery.handlers.commands.user import router as user_commands_router
from delivery.handlers.messages.auto_add import router as auto_add_router
from delivery.handlers.messages.fsm import router as fsm_router
from delivery.handlers.messages.game import router as game_messages_router


def register_handlers(dp: Dispatcher, container: Container) -> None:
    dp.include_router(start_router)
    dp.include_router(help_router)
    dp.include_router(user_commands_router)
    dp.include_router(ai_router)
    dp.include_router(reminder_router)
    dp.include_router(menu_router)
    dp.include_router(cancel_router)
    dp.include_router(dontknow_router)
    dp.include_router(menu_callbacks_router)
    dp.include_router(deck_callbacks_router)
    dp.include_router(study_callbacks_router)
    dp.include_router(quiz_callbacks_router)
    dp.include_router(game_callbacks_router)
    dp.include_router(settings_callbacks_router)
    dp.include_router(delete_callbacks_router)
    dp.include_router(fsm_router)
    dp.include_router(game_messages_router)
    dp.include_router(auto_add_router)
