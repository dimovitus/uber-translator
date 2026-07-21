"""Day streak value objects."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class StreakUpdateResult:
    current_streak: int
    longest_streak: int
    extended: bool = False
    maintained: bool = False
    restarted: bool = False
    studied_today: bool = True


@dataclass(frozen=True)
class StreakState:
    current_streak: int
    longest_streak: int
    last_study_date: datetime | None


@dataclass(frozen=True)
class StreakContext:
    today: date
    yesterday: date
