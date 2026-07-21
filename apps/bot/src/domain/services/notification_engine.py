"""Notification engine — scheduling logic with timezones."""

from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

from domain.entities import ReminderNotification, UserSettings
from domain.value_objects.notification import NotificationType
from shared.timezone import local_date as tz_local_date
from shared.timezone import to_local


class NotificationEngine:
    """Pure logic for daily reminder scheduling."""

    def __init__(self, *, window_minutes: int = 1) -> None:
        self._window = timedelta(minutes=window_minutes)

    def is_reminder_due(
        self,
        settings: UserSettings,
        now_utc: datetime,
    ) -> bool:
        if not settings.reminders_enabled:
            return False

        local_now = to_local(now_utc, settings.timezone)
        reminder_time = self.parse_reminder_time(settings.reminder_time)
        target = datetime.combine(local_now.date(), reminder_time, tzinfo=local_now.tzinfo)

        delta = abs(local_now - target)
        return delta <= self._window

    def local_date(self, now_utc: datetime, timezone: str) -> str:
        return tz_local_date(now_utc, timezone)

    def build_reminder(
        self,
        settings: UserSettings,
        *,
        due_cards_count: int,
        now_utc: datetime | None = None,
    ) -> ReminderNotification:
        now = now_utc or datetime.now(UTC)
        local = to_local(now, settings.timezone)
        notification_type = (
            NotificationType.DUE_CARDS if due_cards_count > 0 else NotificationType.DAILY_REMINDER
        )

        if due_cards_count > 0:
            title = "Пора повторить"
            message = f"У вас {due_cards_count} слов(а) к повторению."
        else:
            title = "Ежедневная практика"
            message = "⚡ Поддержите серию — повторите несколько слов сегодня!"

        return ReminderNotification(
            id=uuid4(),
            user_id=settings.user_id,
            type=notification_type.value,
            title=title,
            message=message,
            due_cards_count=due_cards_count,
            timezone=settings.timezone,
            local_date=local.date().isoformat(),
            scheduled_at=now,
        )

    @staticmethod
    def parse_reminder_time(value: str) -> time:
        try:
            hour_str, minute_str = value.split(":", maxsplit=1)
            hour = int(hour_str)
            minute = int(minute_str)
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                raise ValueError("out of range")
            return time(hour=hour, minute=minute)
        except (ValueError, AttributeError):
            return time(hour=9, minute=0)
