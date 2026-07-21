"""Unit tests for dashboard aggregation logic."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from domain.entities import ReviewLog, StudySession
from domain.services.dashboard_engine import (
    build_activity_chart,
    build_streak_calendar,
    compute_lapse_rate,
    compute_retention_rate,
    grade_distribution,
)
from domain.value_objects.review import ReviewGrade


def _log(grade: int, reviewed_at: datetime) -> ReviewLog:
    return ReviewLog(
        id=uuid4(),
        user_id=uuid4(),
        card_id=uuid4(),
        session_id=None,
        grade=grade,
        response_time_ms=1000,
        stability_before=1.0,
        stability_after=2.0,
        reviewed_at=reviewed_at,
    )


def test_grade_distribution():
    counts = {
        ReviewGrade.AGAIN: 2,
        ReviewGrade.GOOD: 5,
        ReviewGrade.EASY: 1,
    }
    result = grade_distribution(counts)
    assert result == {"again": 2, "hard": 0, "good": 5, "easy": 1}


def test_compute_retention_rate():
    assert compute_retention_rate({"review": 4, "learning": 1}) == 0.8
    assert compute_retention_rate({}) == 0.0


def test_compute_lapse_rate():
    assert compute_lapse_rate(3, 10) == 0.3
    assert compute_lapse_rate(0, 0) == 0.0


def test_build_streak_calendar_marks_studied_days():
    now = datetime(2026, 7, 21, 12, 0, tzinfo=UTC)
    day = now.date().isoformat()
    logs = [_log(ReviewGrade.GOOD, now)]

    calendar = build_streak_calendar(logs, [], days=3, timezone="UTC", now_utc=now)

    assert len(calendar) == 3
    assert calendar[-1].date == day
    assert calendar[-1].studied is True
    assert calendar[-1].reviews == 1
    assert calendar[0].studied is False


def test_build_activity_chart_accuracy():
    now = datetime(2026, 7, 21, 12, 0, tzinfo=UTC)
    yesterday = now - timedelta(days=1)
    logs = [
        _log(ReviewGrade.GOOD, now),
        _log(ReviewGrade.AGAIN, now),
        _log(ReviewGrade.GOOD, yesterday),
    ]
    sessions = [
        StudySession(
            id=uuid4(),
            user_id=uuid4(),
            deck_id=uuid4(),
            cards_reviewed=5,
            cards_new=1,
            duration_sec=600,
            started_at=now,
        ),
    ]

    chart = build_activity_chart(logs, sessions, days=2, timezone="UTC", now_utc=now)

    assert len(chart) == 2
    today = chart[-1]
    assert today.reviews == 2
    assert today.correct == 1
    assert today.accuracy == 0.5
    assert today.study_minutes == 10
