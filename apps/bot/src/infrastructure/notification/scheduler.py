"""Async notification scheduler."""

import asyncio
from collections.abc import Awaitable, Callable

from infrastructure.logging import get_logger

logger = get_logger(__name__)


class NotificationScheduler:
    """Runs periodic daily notification checks."""

    def __init__(self, interval_sec: int) -> None:
        self._interval_sec = interval_sec
        self._task: asyncio.Task | None = None
        self._running = False

    async def run_forever(self, tick: Callable[[], Awaitable[None]]) -> None:
        self._running = True
        logger.info("Notification scheduler started", extra={"interval_sec": self._interval_sec})

        while self._running:
            try:
                await tick()
            except Exception:
                logger.exception("Notification scheduler tick failed")
            await asyncio.sleep(self._interval_sec)

    def start(self, tick: Callable[[], Awaitable[None]]) -> asyncio.Task:
        self._task = asyncio.create_task(self.run_forever(tick))
        return self._task

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
