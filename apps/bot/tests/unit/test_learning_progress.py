"""Unit tests for word mastery progress."""

from datetime import UTC, datetime
from uuid import uuid4

from domain.entities import CardProgress, CardState
from domain.services.learning_progress import LearningProgressEngine
from shared.defaults import LEARNED_CORRECT_THRESHOLD


def _progress(*, correct_answers: int = 0, state: CardState = CardState.NEW) -> CardProgress:
    now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    return CardProgress(
        id=uuid4(),
        user_id=uuid4(),
        card_id=uuid4(),
        state=state,
        stability=0.0,
        difficulty=0.0,
        interval_days=0,
        repetitions=0,
        lapses=0,
        due_at=now,
        last_reviewed_at=None,
        correct_answers=correct_answers,
    )


def test_record_correct_increments_counter():
    engine = LearningProgressEngine()
    updated, result = engine.record_correct(_progress(), now=datetime(2026, 1, 2, tzinfo=UTC))

    assert updated.correct_answers == 1
    assert result.just_learned is False
    assert result.correct_answers == 1


def test_record_correct_marks_learned_at_threshold():
    engine = LearningProgressEngine()
    progress = _progress(correct_answers=LEARNED_CORRECT_THRESHOLD - 1)
    now = datetime(2026, 1, 2, tzinfo=UTC)

    updated, result = engine.record_correct(progress, now=now)

    assert updated.state == CardState.LEARNED
    assert updated.learned_at == now
    assert result.just_learned is True
    assert updated.correct_answers == LEARNED_CORRECT_THRESHOLD


def test_record_incorrect_resets_counter():
    engine = LearningProgressEngine()
    progress = _progress(correct_answers=5)

    updated, result = engine.record_incorrect(progress)

    assert updated.correct_answers == 0
    assert result.demoted_from_learned is False


def test_record_incorrect_demotes_learned_word():
    engine = LearningProgressEngine()
    progress = _progress(
        correct_answers=LEARNED_CORRECT_THRESHOLD,
        state=CardState.LEARNED,
    )

    updated, result = engine.record_incorrect(progress)

    assert updated.state == CardState.RELEARNING
    assert updated.learned_at is None
    assert result.demoted_from_learned is True


def test_learned_word_stays_learned_on_correct():
    engine = LearningProgressEngine()
    progress = _progress(
        correct_answers=LEARNED_CORRECT_THRESHOLD,
        state=CardState.LEARNED,
    )

    updated, result = engine.record_correct(progress)

    assert updated is progress
    assert result.just_learned is False
