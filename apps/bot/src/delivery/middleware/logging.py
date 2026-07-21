"""Request logging middleware."""

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User as TgUser

from infrastructure.logging import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        telegram_id = tg_user.id if tg_user else None

        if isinstance(event, Message):
            logger.info(
                "Incoming message",
                extra={
                    "telegram_id": telegram_id,
                    "text": event.text,
                },
            )
        elif isinstance(event, CallbackQuery):
            logger.info(
                "Incoming callback",
                extra={
                    "telegram_id": telegram_id,
                    "data": event.data,
                },
            )

        return await handler(event, data)
