"""Gamification use cases."""

from datetime import UTC, datetime
from uuid import UUID

from domain.entities import UserStats
from domain.ports import IUserSettingsRepository, IUserStatsRepository
from domain.services.streak_engine import StreakEngine
from domain.value_objects.review import ReviewGrade
from domain.value_objects.streak import StreakState, StreakUpdateResult
from shared.defaults import XP_BONUS_EASY, XP_BONUS_GOOD, XP_PER_REVIEW
from shared.timezone import day_start_utc, to_local


class GamificationService:
    def __init__(
        self,
        stats_repo: IUserStatsRepository,
        settings_repo: IUserSettingsRepository,
        streak_engine: StreakEngine | None = None,
    ) -> None:
        self._stats_repo = stats_repo
        self._settings_repo = settings_repo
        self._streak_engine = streak_engine or StreakEngine()

    async def record_daily_activity(
        self,
        user_id: UUID,
        *,
        now_utc: datetime | None = None,
    ) -> StreakUpdateResult:
        now = now_utc or datetime.now(UTC)
        timezone = await self._resolve_timezone(user_id)
        today = self._local_date(now, timezone)

        stats = await self._ensure_stats(user_id)
        last_study_day = self._study_date(stats.last_study_date, timezone)
        updated, result = self._streak_engine.apply(
            stats,
            context=self._streak_engine.build_context(today),
            last_study_day=last_study_day,
            day_start_utc=self._day_start_utc(today, timezone),
        )
        await self._stats_repo.upsert(updated)
        return result

    async def update_streak(
        self,
        user_id: UUID,
        *,
        now_utc: datetime | None = None,
    ) -> StreakUpdateResult:
        return await self.record_daily_activity(user_id, now_utc=now_utc)

    async def get_streak_state(
        self,
        user_id: UUID,
        *,
        now_utc: datetime | None = None,
    ) -> tuple[StreakState, bool]:
        now = now_utc or datetime.now(UTC)
        timezone = await self._resolve_timezone(user_id)
        today = self._local_date(now, timezone)
        stats = await self._ensure_stats(user_id)
        last_study_day = self._study_date(stats.last_study_date, timezone)
        state = StreakState(
            current_streak=stats.current_streak,
            longest_streak=stats.longest_streak,
            last_study_date=stats.last_study_date,
        )
        at_risk = stats.current_streak > 0 and (last_study_day is None or last_study_day < today)
        return state, at_risk

    async def is_streak_at_risk(self, user_id: UUID, *, now_utc: datetime | None = None) -> bool:
        _, at_risk = await self.get_streak_state(user_id, now_utc=now_utc)
        return at_risk

    async def award_xp(self, user_id: UUID, amount: int, *, grade: int | None = None) -> UserStats:
        if amount <= 0 and grade is None:
            return await self._ensure_stats(user_id)

        stats = await self._ensure_stats(user_id)
        xp = amount
        if grade is not None:
            xp = XP_PER_REVIEW
            if grade >= ReviewGrade.GOOD:
                xp += XP_BONUS_GOOD
            if grade >= ReviewGrade.EASY:
                xp += XP_BONUS_EASY

        stats.total_xp += xp

        return await self._stats_repo.upsert(stats)

    async def record_word_learned(self, user_id: UUID) -> UserStats:
        stats = await self._ensure_stats(user_id)
        stats.cards_learned += 1
        return await self._stats_repo.upsert(stats)

    async def _ensure_stats(self, user_id: UUID) -> UserStats:
        stats = await self._stats_repo.find_by_user_id(user_id)
        if stats is not None:
            return stats
        return UserStats(
            user_id=user_id,
            current_streak=0,
            longest_streak=0,
            total_xp=0,
            cards_learned=0,
            last_study_date=None,
        )

    async def _resolve_timezone(self, user_id: UUID) -> str:
        settings = await self._settings_repo.find_by_user_id(user_id)
        return settings.timezone if settings else "UTC"

    @staticmethod
    def _local_date(moment: datetime, timezone: str) -> datetime.date:
        return to_local(moment, timezone).date()

    @staticmethod
    def _study_date(last_study_date: datetime | None, timezone: str) -> datetime.date | None:
        if last_study_date is None:
            return None
        return GamificationService._local_date(last_study_date, timezone)

    @staticmethod
    def _day_start_utc(day: datetime.date, timezone: str) -> datetime:
        return day_start_utc(day.isoformat(), timezone)
