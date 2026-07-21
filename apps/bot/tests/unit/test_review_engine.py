"""Unit tests for ReviewEngine algorithm."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from domain.entities import CardProgress, CardState
from domain.services.review_engine import REVIEW_INTERVALS, ReviewEngine
from domain.value_objects.review import ReviewGrade


def _progress(*, repetitions: int = 0, lapses: int = 0, state: CardState = CardState.NEW) -> CardProgress:
    now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    return CardProgress(
        id=uuid4(),
        user_id=uuid4(),
        card_id=uuid4(),
        state=state,
        stability=0.0,
        difficulty=0.0,
        interval_days=0,
        repetitions=repetitions,
        lapses=lapses,
        due_at=now,
        last_reviewed_at=None,
    )


def test_intervals_ladder():
    assert REVIEW_INTERVALS == [1, 3, 7, 14, 30, 90]


def test_first_successful_review():
    engine = ReviewEngine()
    reviewed_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    schedule = engine.schedule(_progress(), ReviewGrade.GOOD, reviewed_at=reviewed_at)

    assert schedule.interval_days == 1
    assert schedule.repetitions == 1
    assert schedule.due_at == reviewed_at + timedelta(days=1)
    assert schedule.state == CardState.LEARNING


def test_progression_through_intervals():
    engine = ReviewEngine()
    reviewed_at = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    progress = _progress(state=CardState.LEARNING)

    expected_intervals = [1, 3, 7, 14, 30, 90]
    for index, expected in enumerate(expected_intervals):
        schedule = engine.schedule(progress, ReviewGrade.GOOD, reviewed_at=reviewed_at)
        assert schedule.interval_days == expected
        progress = engine.apply(progress, ReviewGrade.GOOD, reviewed_at=reviewed_at)


def test_failed_review_resets_to_one_day():
    engine = ReviewEngine()
    reviewed_at = datetime(2026, 6, 1, 8, 0, tzinfo=UTC)
    progress = _progress(repetitions=4, state=CardState.REVIEW, lapses=1)

    schedule = engine.schedule(progress, ReviewGrade.AGAIN, reviewed_at=reviewed_at)

    assert schedule.interval_days == 1
    assert schedule.repetitions == 0
    assert schedule.lapses == 2
    assert schedule.state == CardState.RELEARNING
    assert schedule.due_at == reviewed_at + timedelta(days=1)


def test_max_interval_caps_at_90_days():
    engine = ReviewEngine()
    reviewed_at = datetime(2026, 1, 1, tzinfo=UTC)
    progress = _progress(repetitions=5, state=CardState.REVIEW)

    schedule = engine.schedule(progress, ReviewGrade.GOOD, reviewed_at=reviewed_at)

    assert schedule.interval_days == 90
    assert schedule.repetitions == 5
    assert schedule.state == CardState.REVIEW
