"""Unit tests for UserService registration."""

import pytest

from application.user.service import UserService
from infrastructure.persistence.repositories import (
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)


@pytest.fixture
def user_service(session_factory):
    return UserService(
        UserRepository(session_factory),
        UserSettingsRepository(session_factory),
        UserStatsRepository(session_factory),
    )


@pytest.mark.asyncio
async def test_get_or_create_registers_new_user(user_service):
    user, is_new = await user_service.get_or_create(111, "tester", "Tester")
    assert is_new is True
    assert user.telegram_id == 111
    assert user.username == "tester"

    settings = await user_service.get_settings(user.id)
    assert settings is not None
    assert settings.ui_language == "ru"


@pytest.mark.asyncio
async def test_get_or_create_returns_existing_user(user_service):
    first, _ = await user_service.get_or_create(222, "alice", "Alice")
    second, is_new = await user_service.get_or_create(222, "alice", "Alice")

    assert is_new is False
    assert second.id == first.id
