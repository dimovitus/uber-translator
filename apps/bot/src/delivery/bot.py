"""Telegram bot factory and lifecycle."""

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from config import Settings
from delivery.commands import BOT_COMMANDS
from delivery.errors.handlers import register_error_handlers
from delivery.handlers import register_handlers
from delivery.middleware.auth import AuthMiddleware
from delivery.middleware.container import ContainerMiddleware
from delivery.middleware.logging import LoggingMiddleware
from delivery.middleware.rate_limit import RateLimitMiddleware
from di.container import Container
from infrastructure.logging import get_logger

logger = get_logger(__name__)


def _create_fsm_storage(settings: Settings):
    if settings.redis_url in ("", "memory://"):
        return MemoryStorage()

    from aiogram.fsm.storage.redis import RedisStorage
    from redis import Redis as SyncRedis
    from redis.asyncio import Redis

    try:
        SyncRedis.from_url(settings.redis_url).ping()
        redis = Redis.from_url(settings.redis_url)
        return RedisStorage(redis=redis)
    except Exception:
        logger.warning(
            "Redis FSM storage unavailable, falling back to MemoryStorage",
            extra={"redis_url": settings.redis_url},
        )
        return MemoryStorage()


def create_bot(settings: Settings) -> Bot:
    return Bot(token=settings.bot_token)


async def setup_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(BOT_COMMANDS)


def create_dispatcher(container: Container) -> Dispatcher:
    dp = Dispatcher(storage=_create_fsm_storage(container.settings))

    # Outermost first — aiogram executes in reverse registration order
    dp.update.middleware(LoggingMiddleware())
    dp.update.middleware(RateLimitMiddleware())
    dp.update.middleware(AuthMiddleware(container.user_service))
    dp.update.middleware(ContainerMiddleware(container))

    register_handlers(dp, container)
    register_error_handlers(dp)

    return dp


async def start_polling(bot: Bot, dp: Dispatcher) -> None:
    logger.info("Starting bot in polling mode")
    await dp.start_polling(bot)


async def start_webhook(bot: Bot, dp: Dispatcher, settings: Settings) -> None:
    logger.info("Starting bot in webhook mode")
    app = web.Application()
    webhook_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret,
    )
    webhook_handler.register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host=settings.host, port=settings.port)
    await site.start()

    webhook_url = f"{settings.webhook_url.rstrip('/')}{settings.webhook_path}"
    await bot.set_webhook(webhook_url, secret_token=settings.webhook_secret)
    logger.info("Webhook server started", extra={"url": webhook_url, "host": settings.host, "port": settings.port})

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
