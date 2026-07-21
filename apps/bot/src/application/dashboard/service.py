"""Dashboard application service — stats, streak, retention, errors, charts."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from domain.ports import ICardProgressRepository, IUserSettingsRepository, IUserStatsRepository
from domain.ports.dashboard import IDashboardRepository
from domain.services.dashboard_engine import (
    build_activity_chart,
    build_streak_calendar,
    compute_lapse_rate,
    compute_retention_rate,
    day_start_utc,
    grade_distribution,
    to_local,
    to_trend,
)
from domain.value_objects.dashboard import (
    DashboardCharts,
    DashboardRetention,
    DashboardStatistics,
    DashboardStreak,
    ProblemCard,
)


class DashboardService:
    """Read-only analytics for user learning progress."""

    def __init__(
        self,
        dashboard_repo: IDashboardRepository,
        stats_repo: IUserStatsRepository,
        progress_repo: ICardProgressRepository,
        settings_repo: IUserSettingsRepository,
    ) -> None:
        self._dashboard_repo = dashboard_repo
        self._stats_repo = stats_repo
        self._progress_repo = progress_repo
        self._settings_repo = settings_repo

    async def statistics(self, user_id: UUID, *, now_utc: datetime | None = None) -> DashboardStatistics:
        now = now_utc or datetime.now(UTC)
        timezone = await self._resolve_timezone(user_id)
        stats = await self._stats_repo.find_by_user_id(user_id)

        since_7d = now - timedelta(days=7)
        today = to_local(now, timezone).date().isoformat()
        reviews_today = await self._dashboard_repo.count_reviews(
            user_id,
            since=day_start_utc(today, timezone),
        )

        total_reviews = await self._dashboard_repo.count_reviews(user_id)
        successful_7d = await self._dashboard_repo.count_successful_reviews(user_id, since_7d)
        total_7d = await self._dashboard_repo.count_reviews(user_id, since_7d)
        accuracy_7d = round(successful_7d / total_7d, 4) if total_7d else 0.0

        return DashboardStatistics(
            user_id=user_id,
            current_streak=stats.current_streak if stats else 0,
            longest_streak=stats.longest_streak if stats else 0,
            total_xp=stats.total_xp if stats else 0,
            cards_learned=stats.cards_learned if stats else 0,
            total_cards=await self._dashboard_repo.count_cards(user_id),
            due_cards=await self._progress_repo.count_due_cards(user_id),
            reviews_total=total_reviews,
            reviews_today=reviews_today,
            accuracy_7d=accuracy_7d,
            study_sessions_total=await self._dashboard_repo.count_study_sessions(user_id),
            last_study_date=stats.last_study_date if stats else None,
        )

    async def streak(
        self,
        user_id: UUID,
        *,
        days: int = 90,
        now_utc: datetime | None = None,
    ) -> DashboardStreak:
        now = now_utc or datetime.now(UTC)
        timezone = await self._resolve_timezone(user_id)
        stats = await self._stats_repo.find_by_user_id(user_id)

        since = now - timedelta(days=days)
        logs = await self._dashboard_repo.get_review_logs_since(user_id, since)
        sessions = await self._dashboard_repo.get_sessions_since(user_id, since)

        return DashboardStreak(
            current_streak=stats.current_streak if stats else 0,
            longest_streak=stats.longest_streak if stats else 0,
            last_study_date=stats.last_study_date if stats else None,
            calendar=build_streak_calendar(
                logs,
                sessions,
                days=days,
                timezone=timezone,
                now_utc=now,
            ),
        )

    async def retention(self, user_id: UUID) -> DashboardRetention:
        by_state = await self._dashboard_repo.get_state_counts(user_id)
        avg_interval, total_lapses, cards_with_progress = await self._dashboard_repo.get_progress_metrics(
            user_id,
        )
        total_reviews = await self._dashboard_repo.count_reviews(user_id)

        return DashboardRetention(
            total_cards=await self._dashboard_repo.count_cards(user_id),
            cards_with_progress=cards_with_progress,
            retention_rate=compute_retention_rate(by_state),
            avg_interval_days=avg_interval,
            lapse_rate=compute_lapse_rate(total_lapses, total_reviews),
            by_state=by_state,
        )

    async def errors(self, user_id: UUID, *, limit: int = 20) -> list[ProblemCard]:
        return await self._dashboard_repo.get_problem_cards(user_id, limit)

    async def charts(
        self,
        user_id: UUID,
        *,
        days: int = 30,
        now_utc: datetime | None = None,
    ) -> DashboardCharts:
        now = now_utc or datetime.now(UTC)
        timezone = await self._resolve_timezone(user_id)
        since = now - timedelta(days=days)

        logs = await self._dashboard_repo.get_review_logs_since(user_id, since)
        sessions = await self._dashboard_repo.get_sessions_since(user_id, since)
        activity = build_activity_chart(logs, sessions, days=days, timezone=timezone, now_utc=now)

        grade_counts = await self._dashboard_repo.get_grade_counts(user_id, since)
        by_state = await self._dashboard_repo.get_state_counts(user_id)

        return DashboardCharts(
            activity=activity,
            grade_distribution=grade_distribution(grade_counts),
            state_distribution=by_state,
            reviews_trend=to_trend(activity, "reviews"),
            accuracy_trend=to_trend(activity, "accuracy"),
        )

    async def _resolve_timezone(self, user_id: UUID) -> str:
        settings = await self._settings_repo.find_by_user_id(user_id)
        return settings.timezone if settings else "UTC"
