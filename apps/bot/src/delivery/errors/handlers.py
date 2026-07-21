"""Global error handlers for Telegram updates."""

from aiogram import Dispatcher
from aiogram.types import ErrorEvent

from delivery.errors import DeliveryError, RateLimitExceeded, UnauthorizedError
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter
from infrastructure.logging import get_logger
from domain.errors import DictionaryError, WordNotFoundError
from shared import BotError, NotFoundError

logger = get_logger(__name__)


def register_error_handlers(dp: Dispatcher) -> None:
    @dp.errors()
    async def on_error(event: ErrorEvent):
        exception = event.exception
        update = event.update

        if isinstance(exception, RateLimitExceeded):
            await _reply(update, MenuPresenter.rate_limit_exceeded())
            return True

        if isinstance(exception, UnauthorizedError):
            logger.warning("Unauthorized update received")
            return True

        if isinstance(exception, NotFoundError):
            await _reply(update, "Запись не найдена.")
            return True

        if isinstance(exception, DictionaryError):
            await _reply(update, str(exception) or MenuPresenter.generic_error())
            return True

        if isinstance(exception, (DeliveryError, BotError)):
            logger.error("Application error", exc_info=exception)
            await _reply(update, MenuPresenter.generic_error())
            return True

        logger.exception("Unhandled error", exc_info=exception)
        await _reply(update, MenuPresenter.generic_error())
        return True


async def _reply(update, text: str) -> None:
    if update.message:
        await update.message.answer(text, reply_markup=KeyboardFactory.main_menu())
        return

    if update.callback_query:
        await update.callback_query.answer(text, show_alert=True)
        if update.callback_query.message:
            await update.callback_query.message.answer(
                text,
                reply_markup=KeyboardFactory.main_menu(),
            )
