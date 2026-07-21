"""Integration tests for DI container wiring."""

import pytest

from config import Settings
from di.container import Container, create_container
from infrastructure.persistence.schema import Base


@pytest.fixture
async def container():
    settings = Settings(
        bot_token="test-token",
        database_url="sqlite+aiosqlite:///:memory:",
        redis_url="memory://",
        gemini_api_key=None,
        openai_api_key=None,
    )
    instance = create_container(settings)
    async with instance.database.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield instance
    await instance.shutdown()


@pytest.mark.asyncio
async def test_container_wires_core_services(container):
    assert container.user_service is not None
    assert container.dictionary_service is not None
    assert container.study_service is not None
    assert container.quiz_engine_service is not None
    assert container.dashboard_service is not None
    assert container.gamification_service is not None
    assert container.settings_service is not None
    assert container.notification_engine_service is not None
    assert container.translation_service is not None
    assert container.review_engine_service is not None
    assert container.job_queue is not None
    assert container.cache is not None
    assert container.card_selector is not None


@pytest.mark.asyncio
async def test_build_notification_service_uses_shared_repos(container):
    from infrastructure.notification.sender import LoggingNotificationSender

    service = container.build_notification_service(LoggingNotificationSender())
    result = await service.run_daily_check()
    assert result.checked_users >= 0


@pytest.mark.asyncio
async def test_job_queue_enqueue_dequeue(container):
    job_id = await container.job_queue.enqueue("test.job", {"ok": True})
    job = await container.job_queue.dequeue()
    assert job is not None
    assert job["id"] == job_id
    assert job["name"] == "test.job"


def test_create_container_without_global_ai():
    settings = Settings(bot_token="test-token", redis_url="memory://", gemini_api_key=None, openai_api_key=None)
    container = Container(settings)
    assert container.settings_service is not None
