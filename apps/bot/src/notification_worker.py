"""Notification scheduler worker entrypoint."""

import asyncio

from aiogram import Bot

from config import get_settings
from di.container import create_container
from infrastructure.logging import setup_logging
from infrastructure.notification.sender import TelegramNotificationSender
from infrastructure.telemetry import setup_telemetry

DAILY_CHECK_JOB = "notification.daily_check"


async def _enqueue_loop(container, interval_sec: int, stop: asyncio.Event) -> None:
    while not stop.is_set():
        await container.job_queue.enqueue(DAILY_CHECK_JOB, {})
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval_sec)
        except asyncio.TimeoutError:
            continue


async def _process_loop(container, notification_service, stop: asyncio.Event) -> None:
    while not stop.is_set():
        job = await container.job_queue.dequeue(timeout_sec=1)
        if job is None:
            await asyncio.sleep(0.1)
            continue
        if job.get("name") == DAILY_CHECK_JOB:
            await notification_service.run_daily_check()


async def main() -> None:
    settings = get_settings()
    setup_logging(level=settings.log_level, log_format=settings.log_format)
    setup_telemetry("vocab-notification-worker")

    container = create_container(settings)
    bot = Bot(token=settings.bot_token)
    notification_service = container.build_notification_service(
        TelegramNotificationSender(bot, container.user_repo),
    )

    stop = asyncio.Event()
    producer = asyncio.create_task(_enqueue_loop(container, settings.notification_scheduler_interval_sec, stop))
    consumer = asyncio.create_task(_process_loop(container, notification_service, stop))

    try:
        await asyncio.gather(producer, consumer)
    except asyncio.CancelledError:
        stop.set()
        raise
    finally:
        stop.set()
        producer.cancel()
        consumer.cancel()
        await bot.session.close()
        await container.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
