"""Notification sender adapters."""

from aiogram import Bot

from domain.entities import ReminderNotification
from domain.ports import IUserRepository
from infrastructure.logging import get_logger

logger = get_logger(__name__)


class LoggingNotificationSender:
    """Logs notifications without Telegram delivery."""

    async def send(self, notification: ReminderNotification) -> None:
        logger.info(
            "Notification sent",
            extra={
                "user_id": str(notification.user_id),
                "type": notification.type,
                "title": notification.title,
                "message": notification.message,
                "due_cards_count": notification.due_cards_count,
                "timezone": notification.timezone,
                "local_date": notification.local_date,
            },
        )


class TelegramNotificationSender:
    """Sends reminder notifications via Telegram Bot API."""

    def __init__(self, bot: Bot, user_repo: IUserRepository) -> None:
        self._bot = bot
        self._user_repo = user_repo

    async def send(self, notification: ReminderNotification) -> None:
        user = await self._user_repo.find_by_id(notification.user_id)
        if user is None:
            logger.warning(
                "Notification skipped — user not found",
                extra={"user_id": str(notification.user_id)},
            )
            return

        text = f"{notification.title}\n\n{notification.message}"
        await self._bot.send_message(user.telegram_id, text)
        logger.info(
            "Telegram notification delivered",
            extra={
                "user_id": str(notification.user_id),
                "telegram_id": user.telegram_id,
                "type": notification.type,
            },
        )
