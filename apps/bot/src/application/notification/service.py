"""Notification engine application service."""

from datetime import UTC, datetime
from uuid import UUID

from domain.entities import DailyCheckResult, ReminderNotification, UserSettings
from domain.ports import ICardProgressRepository, INotificationLogRepository, IUserSettingsRepository
from domain.ports.notification import INotificationSender
from domain.services.notification_engine import NotificationEngine
from domain.value_objects.notification import NotificationType


class NotificationEngineService:
    """Daily checks, reminders, timezone-aware scheduling."""

    def __init__(
        self,
        settings_repo: IUserSettingsRepository,
        progress_repo: ICardProgressRepository,
        notification_log_repo: INotificationLogRepository,
        sender: INotificationSender,
        engine: NotificationEngine | None = None,
    ) -> None:
        self._settings_repo = settings_repo
        self._progress_repo = progress_repo
        self._notification_log_repo = notification_log_repo
        self._sender = sender
        self._engine = engine or NotificationEngine()

    async def run_daily_check(self, now_utc: datetime | None = None) -> DailyCheckResult:
        now = now_utc or datetime.now(UTC)
        users = await self._settings_repo.find_reminder_enabled()

        sent: list[ReminderNotification] = []
        skipped = 0

        for settings in users:
            notification = await self._process_user(settings, now)
            if notification is None:
                skipped += 1
                continue
            sent.append(notification)

        return DailyCheckResult(
            checked_users=len(users),
            sent_notifications=len(sent),
            skipped_users=skipped,
            notifications=sent,
        )

    async def preview_reminder(
        self,
        user_id: UUID,
        *,
        now_utc: datetime | None = None,
    ) -> ReminderNotification | None:
        settings = await self._settings_repo.find_by_user_id(user_id)
        if settings is None or not settings.reminders_enabled:
            return None

        now = now_utc or datetime.now(UTC)
        due_count = await self._progress_repo.count_due_cards(user_id)
        return self._engine.build_reminder(settings, due_cards_count=due_count, now_utc=now)

    async def _process_user(
        self,
        settings: UserSettings,
        now_utc: datetime,
    ) -> ReminderNotification | None:
        if not self._engine.is_reminder_due(settings, now_utc):
            return None

        local_date = self._engine.local_date(now_utc, settings.timezone)
        claimed = await self._notification_log_repo.try_log_sent(
            settings.user_id,
            NotificationType.DAILY_REMINDER.value,
            local_date,
            now_utc,
        )
        if not claimed:
            return None

        due_count = await self._progress_repo.count_due_cards(settings.user_id)
        notification = self._engine.build_reminder(
            settings,
            due_cards_count=due_count,
            now_utc=now_utc,
        )

        await self._sender.send(notification)
        return notification
