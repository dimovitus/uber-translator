"""Application entrypoint."""

import asyncio

from config import get_settings
from delivery.bot import create_bot, create_dispatcher, setup_bot_commands, start_polling, start_webhook
from di.container import create_container
from infrastructure.logging import setup_logging
from infrastructure.persistence.migrations import run_migrations
from infrastructure.telemetry import setup_telemetry


async def main() -> None:
    settings = get_settings()
    setup_telemetry("vocab-bot")

    container = create_container(settings)
    bot = create_bot(settings)
    await setup_bot_commands(bot)
    dp = create_dispatcher(container)

    try:
        if settings.use_webhook:
            await start_webhook(bot, dp, settings)
        else:
            await start_polling(bot, dp)
    finally:
        await bot.session.close()
        await container.shutdown()


if __name__ == "__main__":
    settings = get_settings()
    setup_logging(level=settings.log_level, log_format=settings.log_format)
    run_migrations()
    asyncio.run(main())
