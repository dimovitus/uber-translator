"""Integration tests for ReviewEngineService."""

import pytest

from application.review.service import ReviewEngineService
from domain.services.review_engine import ReviewEngine
from domain.value_objects.review import ReviewGrade
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
)


@pytest.fixture
async def review_service(session_factory, dictionary_service):
    service, user = dictionary_service
    engine_service = ReviewEngineService(
        CardProgressRepository(session_factory),
        CardRepository(session_factory),
        ReviewEngine(),
    )
    return engine_service, user, service


@pytest.mark.asyncio
async def test_review_word_returns_next_date(review_service):
    engine_service, user, dictionary = review_service

    entry = await dictionary.add_word(user.id, "review-me", translation="повтори")

    schedule = await engine_service.review_word(user.id, entry.id, ReviewGrade.GOOD)

    assert schedule.word_id == entry.id
    assert schedule.interval_days == 1
    assert schedule.repetitions == 1

    current = await engine_service.get_schedule(user.id, entry.id)
    assert current.due_at == schedule.due_at


@pytest.mark.asyncio
async def test_review_progression(review_service):
    engine_service, user, dictionary = review_service
    entry = await dictionary.add_word(user.id, "ladder", translation="лестница")

    first = await engine_service.review_word(user.id, entry.id, ReviewGrade.GOOD)
    assert first.interval_days == 1

    second = await engine_service.review_word(user.id, entry.id, ReviewGrade.GOOD)
    assert second.interval_days == 3
    assert second.repetitions == 2


@pytest.mark.asyncio
async def test_failed_review_resets(review_service):
    engine_service, user, dictionary = review_service
    entry = await dictionary.add_word(user.id, "reset", translation="сброс")

    await engine_service.review_word(user.id, entry.id, ReviewGrade.GOOD)
    await engine_service.review_word(user.id, entry.id, ReviewGrade.GOOD)

    failed = await engine_service.review_word(user.id, entry.id, ReviewGrade.AGAIN)
    assert failed.interval_days == 1
    assert failed.repetitions == 0
    assert failed.lapses == 1
