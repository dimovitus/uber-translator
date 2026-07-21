"""Integration tests for NotificationEngineService."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from application.notification.service import NotificationEngineService
from domain.services.notification_engine import NotificationEngine
from infrastructure.notification.sender import LoggingNotificationSender
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    NotificationLogRepository,
    UserSettingsRepository,
)


@pytest.fixture
async def notification_service(session_factory):
    return NotificationEngineService(
        UserSettingsRepository(session_factory),
        CardProgressRepository(session_factory),
        NotificationLogRepository(session_factory),
        sender=LoggingNotificationSender(),
        engine=NotificationEngine(window_minutes=5),
    )


@pytest.mark.asyncio
async def test_daily_check_sends_once(dictionary_service, notification_service, session_factory):
    dictionary, user = dictionary_service
    settings_repo = UserSettingsRepository(session_factory)

    settings = await settings_repo.find_by_user_id(user.id)
    assert settings is not None
    await settings_repo.upsert(
        replace(
            settings,
            timezone="UTC",
            reminder_time="09:00",
            reminders_enabled=True,
        ),
    )

    await dictionary.add_word(user.id, "notify", translation="уведомление")

    now = datetime(2026, 1, 15, 9, 0, tzinfo=UTC)
    first = await notification_service.run_daily_check(now_utc=now)
    second = await notification_service.run_daily_check(now_utc=now)

    assert first.sent_notifications == 1
    assert second.sent_notifications == 0
    assert first.notifications[0].due_cards_count >= 1


@pytest.mark.asyncio
async def test_preview_reminder(dictionary_service, notification_service):
    dictionary, user = dictionary_service
    await dictionary.add_word(user.id, "preview", translation="превью")

    reminder = await notification_service.preview_reminder(user.id)
    assert reminder is not None
    assert reminder.user_id == user.id
