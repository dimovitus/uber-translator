"""Auth middleware — register user and inject into handler context."""

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from application.user.service import UserService
from infrastructure.logging import get_logger

logger = get_logger(__name__)


class AuthMiddleware(BaseMiddleware):
    def __init__(self, user_service: UserService) -> None:
        self._user_service = user_service

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        locale = tg_user.language_code or "ru"
        user, is_new = await self._user_service.get_or_create(
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            locale=locale,
        )

        data["user"] = user
        data["is_new_user"] = is_new

        logger.debug(
            "User authenticated",
            extra={"telegram_id": tg_user.id, "is_new": is_new},
        )
        return await handler(event, data)
