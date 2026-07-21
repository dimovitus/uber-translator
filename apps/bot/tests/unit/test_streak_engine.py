"""Unit tests for day streak engine."""

from datetime import UTC, date, datetime
from uuid import uuid4

from domain.entities import UserStats
from domain.services.streak_engine import StreakEngine
from domain.value_objects.streak import StreakContext


def _stats(*, current: int = 0, longest: int = 0, last: datetime | None = None) -> UserStats:
    return UserStats(
        user_id=uuid4(),
        current_streak=current,
        longest_streak=longest,
        total_xp=0,
        cards_learned=0,
        last_study_date=last,
    )


def _ctx(today: date) -> StreakContext:
    return StreakEngine().build_context(today)


def test_first_activity_starts_streak():
    engine = StreakEngine()
    today = date(2026, 7, 21)
    day_start = datetime(2026, 7, 21, tzinfo=UTC)

    updated, result = engine.apply(_stats(), context=_ctx(today), last_study_day=None, day_start_utc=day_start)

    assert updated.current_streak == 1
    assert result.restarted is True
    assert result.extended is False


def test_consecutive_day_extends_streak():
    engine = StreakEngine()
    today = date(2026, 7, 21)
    yesterday_start = datetime(2026, 7, 20, tzinfo=UTC)

    updated, result = engine.apply(
        _stats(current=4, longest=4, last=yesterday_start),
        context=_ctx(today),
        last_study_day=date(2026, 7, 20),
        day_start_utc=datetime(2026, 7, 21, tzinfo=UTC),
    )

    assert updated.current_streak == 5
    assert result.extended is True
    assert updated.longest_streak == 5


def test_same_day_is_maintained():
    engine = StreakEngine()
    today = date(2026, 7, 21)
    today_start = datetime(2026, 7, 21, tzinfo=UTC)

    updated, result = engine.apply(
        _stats(current=5, longest=5, last=today_start),
        context=_ctx(today),
        last_study_day=today,
        day_start_utc=today_start,
    )

    assert updated.current_streak == 5
    assert result.maintained is True


def test_gap_resets_streak():
    engine = StreakEngine()
    today = date(2026, 7, 21)
    old = datetime(2026, 7, 18, tzinfo=UTC)

    updated, result = engine.apply(
        _stats(current=10, longest=10, last=old),
        context=_ctx(today),
        last_study_day=date(2026, 7, 18),
        day_start_utc=datetime(2026, 7, 21, tzinfo=UTC),
    )

    assert updated.current_streak == 1
    assert result.restarted is True
    assert updated.longest_streak == 10
