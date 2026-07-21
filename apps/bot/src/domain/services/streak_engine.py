"""Pure day streak logic (Duolingo-style consecutive days)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta

from domain.entities import UserStats
from domain.value_objects.streak import StreakContext, StreakState, StreakUpdateResult


class StreakEngine:
    """Updates streak when the user completes learning activity on a calendar day."""

    def build_context(self, today: date) -> StreakContext:
        return StreakContext(today=today, yesterday=today - timedelta(days=1))

    def apply(
        self,
        stats: UserStats,
        *,
        context: StreakContext,
        last_study_day: date | None,
        day_start_utc: datetime,
    ) -> tuple[UserStats, StreakUpdateResult]:
        if last_study_day == context.today:
            return stats, StreakUpdateResult(
                current_streak=stats.current_streak,
                longest_streak=stats.longest_streak,
                maintained=True,
                studied_today=True,
            )

        if last_study_day == context.yesterday:
            current = stats.current_streak + 1
            updated = replace(
                stats,
                current_streak=current,
                longest_streak=max(stats.longest_streak, current),
                last_study_date=day_start_utc,
            )
            return updated, StreakUpdateResult(
                current_streak=current,
                longest_streak=updated.longest_streak,
                extended=True,
                studied_today=True,
            )

        current = 1
        updated = replace(
            stats,
            current_streak=current,
            longest_streak=max(stats.longest_streak, current),
            last_study_date=day_start_utc,
        )
        return updated, StreakUpdateResult(
            current_streak=current,
            longest_streak=updated.longest_streak,
            restarted=True,
            studied_today=True,
        )

    @staticmethod
    def is_at_risk(
        stats: StreakState,
        *,
        today: date,
    ) -> bool:
        if stats.current_streak <= 0:
            return False
        if stats.last_study_date is None:
            return True
        last_day = stats.last_study_date.date()
        return last_day < today
