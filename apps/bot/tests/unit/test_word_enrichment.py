"""Tests for word enrichment (AI examples)."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from delivery.presenters.ai import AIPresenter
from delivery.handlers.word_enrichment import fetch_word_examples
from domain.entities import AIExamplesResult, User


class FakeAIEngine:
    async def examples(self, context):
        return AIExamplesResult(
            examples=[f"Example with {context.term}."],
            provider="fake",
            transcription="кондакшн",
        )


class FakeSettingsService:
    async def get(self, user_id):
        return SimpleNamespace(learning_language="en", native_language="ru")


@pytest.fixture
def user():
    now = datetime.now(UTC)
    return User(
        id=uuid4(),
        telegram_id=123,
        username="tester",
        first_name="Test",
        locale="ru",
        created_at=now,
        last_active_at=now,
    )


@pytest.fixture
def container_with_ai(user):
    async def ai_engine_for_user(user_id):
        return FakeAIEngine()

    return SimpleNamespace(
        ai_engine_for_user=ai_engine_for_user,
        settings_service=FakeSettingsService(),
    )


@pytest.fixture
def container_without_ai():
    async def ai_engine_for_user(user_id):
        return None

    return SimpleNamespace(
        ai_engine_for_user=ai_engine_for_user,
        settings_service=FakeSettingsService(),
    )


@pytest.mark.asyncio
async def test_fetch_word_examples_returns_formatted_text(container_with_ai, user):
    text = await fetch_word_examples(
        container_with_ai,
        user,
        term="conclusion",
        translation="заключение",
    )

    assert text is not None
    assert "Примеры" in text
    assert "Транскрипция" in text
    assert "кондакшн" in text
    assert "conclusion" in text


def test_ai_presenter_examples_includes_transcription():
    text = AIPresenter.examples(
        AIExamplesResult(
            examples=["Example one."],
            provider="fake",
            transcription="кондактинг",
        ),
    )

    assert "🔤 Транскрипция: кондактинг" in text
    assert "📚 Примеры:" in text


@pytest.mark.asyncio
async def test_fetch_word_examples_returns_none_without_ai(container_without_ai, user):
    text = await fetch_word_examples(
        container_without_ai,
        user,
        term="conclusion",
        translation="заключение",
    )

    assert text is None
