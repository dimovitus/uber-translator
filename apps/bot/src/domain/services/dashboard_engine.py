"""Pure dashboard aggregation logic."""

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from domain.entities import ReviewLog, StudySession
from domain.value_objects.dashboard import ActivityChartPoint, ChartPoint, StreakDay
from domain.value_objects.review import ReviewGrade
from shared.timezone import day_start_utc, local_date, to_local


def build_streak_calendar(
    logs: list[ReviewLog],
    sessions: list[StudySession],
    *,
    days: int,
    timezone: str,
    now_utc: datetime,
) -> list[StreakDay]:
    local_now = to_local(now_utc, timezone).date()
    reviews_by_day: dict[str, int] = defaultdict(int)

    for log in logs:
        day = local_date(log.reviewed_at, timezone)
        reviews_by_day[day] += 1

    for session in sessions:
        day = local_date(session.started_at, timezone)
        if reviews_by_day[day] == 0 and session.cards_reviewed > 0:
            reviews_by_day[day] += session.cards_reviewed

    calendar: list[StreakDay] = []
    for offset in range(days - 1, -1, -1):
        day = (local_now - timedelta(days=offset)).isoformat()
        count = reviews_by_day.get(day, 0)
        calendar.append(StreakDay(date=day, studied=count > 0, reviews=count))

    return calendar


def build_activity_chart(
    logs: list[ReviewLog],
    sessions: list[StudySession],
    *,
    days: int,
    timezone: str,
    now_utc: datetime,
) -> list[ActivityChartPoint]:
    local_now = to_local(now_utc, timezone).date()
    start_day = local_now - timedelta(days=days - 1)

    reviews_by_day: dict[str, int] = defaultdict(int)
    correct_by_day: dict[str, int] = defaultdict(int)
    minutes_by_day: dict[str, int] = defaultdict(int)

    for log in logs:
        day = local_date(log.reviewed_at, timezone)
        if day < start_day.isoformat():
            continue
        reviews_by_day[day] += 1
        if ReviewGrade.is_success(log.grade):
            correct_by_day[day] += 1

    for session in sessions:
        day = local_date(session.started_at, timezone)
        if day < start_day.isoformat():
            continue
        minutes_by_day[day] += session.duration_sec // 60

    points: list[ActivityChartPoint] = []
    for offset in range(days):
        day = (start_day + timedelta(days=offset)).isoformat()
        reviews = reviews_by_day.get(day, 0)
        correct = correct_by_day.get(day, 0)
        accuracy = correct / reviews if reviews else 0.0
        points.append(
            ActivityChartPoint(
                date=day,
                reviews=reviews,
                correct=correct,
                study_minutes=minutes_by_day.get(day, 0),
                accuracy=round(accuracy, 4),
            ),
        )

    return points


def to_trend(points: list[ActivityChartPoint], field: str) -> list[ChartPoint]:
    return [ChartPoint(date=point.date, value=float(getattr(point, field))) for point in points]


def grade_distribution(counts: dict[int, int]) -> dict[str, int]:
    return {
        "again": counts.get(ReviewGrade.AGAIN, 0),
        "hard": counts.get(ReviewGrade.HARD, 0),
        "good": counts.get(ReviewGrade.GOOD, 0),
        "easy": counts.get(ReviewGrade.EASY, 0),
    }


def compute_retention_rate(by_state: dict[str, int]) -> float:
    total = sum(by_state.values())
    if total == 0:
        return 0.0
    retained = by_state.get("review", 0)
    return round(retained / total, 4)


def compute_lapse_rate(total_lapses: int, total_reviews: int) -> float:
    if total_reviews == 0:
        return 0.0
    return round(total_lapses / total_reviews, 4)
