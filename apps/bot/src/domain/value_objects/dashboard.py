"""Dashboard read-model value objects."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from domain.entities import CardState


@dataclass
class DashboardStatistics:
    user_id: UUID
    current_streak: int
    longest_streak: int
    total_xp: int
    cards_learned: int
    total_cards: int
    due_cards: int
    reviews_total: int
    reviews_today: int
    accuracy_7d: float
    study_sessions_total: int
    last_study_date: datetime | None


@dataclass
class StreakDay:
    date: str
    studied: bool
    reviews: int


@dataclass
class DashboardStreak:
    current_streak: int
    longest_streak: int
    last_study_date: datetime | None
    calendar: list[StreakDay] = field(default_factory=list)


@dataclass
class DashboardRetention:
    total_cards: int
    cards_with_progress: int
    retention_rate: float
    avg_interval_days: float
    lapse_rate: float
    by_state: dict[str, int] = field(default_factory=dict)


@dataclass
class ProblemCard:
    card_id: UUID
    term: str
    translation: str
    lapses: int
    state: CardState
    error_rate: float
    total_reviews: int
    last_reviewed_at: datetime | None


@dataclass
class ActivityChartPoint:
    date: str
    reviews: int
    correct: int
    study_minutes: int
    accuracy: float


@dataclass
class ChartPoint:
    date: str
    value: float


@dataclass
class DashboardCharts:
    activity: list[ActivityChartPoint] = field(default_factory=list)
    grade_distribution: dict[str, int] = field(default_factory=dict)
    state_distribution: dict[str, int] = field(default_factory=dict)
    reviews_trend: list[ChartPoint] = field(default_factory=list)
    accuracy_trend: list[ChartPoint] = field(default_factory=list)
