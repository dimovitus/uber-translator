"""In-memory rate limiting middleware."""

import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from delivery.errors import RateLimitExceeded
from infrastructure.logging import get_logger

logger = get_logger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, *, max_requests: int = 30, window_sec: int = 60) -> None:
        self._max_requests = max_requests
        self._window_sec = window_sec
        self._requests: dict[int, deque[float]] = defaultdict(deque)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        now = time.monotonic()
        queue = self._requests[tg_user.id]

        while queue and now - queue[0] > self._window_sec:
            queue.popleft()

        if not queue:
            self._requests.pop(tg_user.id, None)
            queue = self._requests[tg_user.id]

        if len(queue) >= self._max_requests:
            logger.warning("Rate limit exceeded", extra={"telegram_id": tg_user.id})
            raise RateLimitExceeded(f"Rate limit for user {tg_user.id}")

        queue.append(now)
        return await handler(event, data)
