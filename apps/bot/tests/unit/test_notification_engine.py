"""Unit tests for NotificationEngine timezone logic."""

from datetime import UTC, datetime
from uuid import uuid4

from domain.entities import UserSettings
from domain.services.notification_engine import NotificationEngine


def _settings(*, timezone: str = "UTC", reminder_time: str = "09:00", enabled: bool = True):
    return UserSettings(
        user_id=uuid4(),
        ui_language="ru",
        native_language="ru",
        learning_language="en",
        daily_new_limit=20,
        daily_review_limit=100,
        reminders_enabled=enabled,
        timezone=timezone,
        reminder_time=reminder_time,
    )


def test_reminder_due_at_exact_time():
    engine = NotificationEngine(window_minutes=1)
    settings = _settings(timezone="UTC", reminder_time="09:00")
    now = datetime(2026, 1, 15, 9, 0, tzinfo=UTC)

    assert engine.is_reminder_due(settings, now) is True


def test_reminder_not_due_when_disabled():
    engine = NotificationEngine()
    settings = _settings(enabled=False)
    now = datetime(2026, 1, 15, 9, 0, tzinfo=UTC)

    assert engine.is_reminder_due(settings, now) is False


def test_reminder_respects_timezone():
    engine = NotificationEngine(window_minutes=1)
    settings = _settings(timezone="Europe/Moscow", reminder_time="12:00")
    # 09:00 UTC = 12:00 MSK (winter)
    now = datetime(2026, 1, 15, 9, 0, tzinfo=UTC)

    assert engine.is_reminder_due(settings, now) is True


def test_build_reminder_with_due_cards():
    engine = NotificationEngine()
    settings = _settings()
    now = datetime(2026, 1, 15, 9, 0, tzinfo=UTC)

    notification = engine.build_reminder(settings, due_cards_count=5, now_utc=now)

    assert notification.due_cards_count == 5
    assert "5" in notification.message
    assert notification.local_date == "2026-01-15"


def test_parse_reminder_time_invalid_falls_back_to_default():
    assert NotificationEngine.parse_reminder_time("invalid").hour == 9
    assert NotificationEngine.parse_reminder_time("25:99").hour == 9
