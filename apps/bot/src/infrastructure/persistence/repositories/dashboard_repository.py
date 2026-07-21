"""Dashboard read repository — aggregation queries."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import case, func, select

from domain.entities import CardState, ReviewLog, StudySession
from domain.value_objects.dashboard import ProblemCard
from infrastructure.persistence.mappers import to_review_log, to_study_session
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import (
    CardModel,
    CardProgressModel,
    DeckModel,
    ReviewLogModel,
    StudySessionModel,
)


class DashboardRepository(BaseRepository):
    async def count_cards(self, user_id: UUID) -> int:
        async with self._session_factory() as session:
            result = await session.execute(
                select(func.count(CardModel.id))
                .select_from(CardModel)
                .join(DeckModel, DeckModel.id == CardModel.deck_id)
                .where(DeckModel.user_id == str(user_id)),
            )
            return int(result.scalar_one())

    async def count_study_sessions(self, user_id: UUID) -> int:
        async with self._session_factory() as session:
            result = await session.execute(
                select(func.count(StudySessionModel.id)).where(
                    StudySessionModel.user_id == str(user_id),
                ),
            )
            return int(result.scalar_one())

    async def get_state_counts(self, user_id: UUID) -> dict[str, int]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel.state, func.count())
                .where(CardProgressModel.user_id == str(user_id))
                .group_by(CardProgressModel.state),
            )
            return {state: int(count) for state, count in result.all()}

    async def get_progress_metrics(self, user_id: UUID) -> tuple[float, int, int]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(
                    func.avg(CardProgressModel.interval_days),
                    func.coalesce(func.sum(CardProgressModel.lapses), 0),
                    func.count(CardProgressModel.id),
                ).where(CardProgressModel.user_id == str(user_id)),
            )
            avg_interval, total_lapses, total = result.one()
            return (
                round(float(avg_interval or 0.0), 2),
                int(total_lapses or 0),
                int(total or 0),
            )

    async def get_grade_counts(
        self,
        user_id: UUID,
        since: datetime | None = None,
    ) -> dict[int, int]:
        async with self._session_factory() as session:
            stmt = select(ReviewLogModel.grade, func.count()).where(
                ReviewLogModel.user_id == str(user_id),
            )
            if since is not None:
                stmt = stmt.where(ReviewLogModel.reviewed_at >= since)
            stmt = stmt.group_by(ReviewLogModel.grade)
            result = await session.execute(stmt)
            return {int(grade): int(count) for grade, count in result.all()}

    async def count_reviews(self, user_id: UUID, since: datetime | None = None) -> int:
        async with self._session_factory() as session:
            stmt = select(func.count(ReviewLogModel.id)).where(
                ReviewLogModel.user_id == str(user_id),
            )
            if since is not None:
                stmt = stmt.where(ReviewLogModel.reviewed_at >= since)
            result = await session.execute(stmt)
            return int(result.scalar_one())

    async def count_successful_reviews(
        self,
        user_id: UUID,
        since: datetime | None = None,
    ) -> int:
        async with self._session_factory() as session:
            stmt = select(func.count(ReviewLogModel.id)).where(
                ReviewLogModel.user_id == str(user_id),
                ReviewLogModel.grade >= 2,
            )
            if since is not None:
                stmt = stmt.where(ReviewLogModel.reviewed_at >= since)
            result = await session.execute(stmt)
            return int(result.scalar_one())

    async def get_review_logs_since(self, user_id: UUID, since: datetime) -> list[ReviewLog]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ReviewLogModel)
                .where(
                    ReviewLogModel.user_id == str(user_id),
                    ReviewLogModel.reviewed_at >= since,
                )
                .order_by(ReviewLogModel.reviewed_at.asc()),
            )
            return [to_review_log(model) for model in result.scalars().all()]

    async def get_sessions_since(self, user_id: UUID, since: datetime) -> list[StudySession]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(StudySessionModel)
                .where(
                    StudySessionModel.user_id == str(user_id),
                    StudySessionModel.started_at >= since,
                )
                .order_by(StudySessionModel.started_at.asc()),
            )
            return [to_study_session(model) for model in result.scalars().all()]

    async def get_problem_cards(self, user_id: UUID, limit: int) -> list[ProblemCard]:
        error_count = func.coalesce(
            func.sum(case((ReviewLogModel.grade < 2, 1), else_=0)),
            0,
        )
        total_reviews = func.count(ReviewLogModel.id)

        async with self._session_factory() as session:
            result = await session.execute(
                select(
                    CardProgressModel.card_id,
                    CardModel.term,
                    CardModel.translation,
                    CardProgressModel.lapses,
                    CardProgressModel.state,
                    CardProgressModel.last_reviewed_at,
                    error_count.label("errors"),
                    total_reviews.label("total_reviews"),
                )
                .join(CardModel, CardModel.id == CardProgressModel.card_id)
                .join(DeckModel, DeckModel.id == CardModel.deck_id)
                .outerjoin(
                    ReviewLogModel,
                    (ReviewLogModel.card_id == CardProgressModel.card_id)
                    & (ReviewLogModel.user_id == CardProgressModel.user_id),
                )
                .where(
                    CardProgressModel.user_id == str(user_id),
                    DeckModel.user_id == str(user_id),
                )
                .group_by(
                    CardProgressModel.card_id,
                    CardModel.term,
                    CardModel.translation,
                    CardProgressModel.lapses,
                    CardProgressModel.state,
                    CardProgressModel.last_reviewed_at,
                )
                .having((total_reviews > 0) | (CardProgressModel.lapses > 0))
                .order_by(
                    CardProgressModel.lapses.desc(),
                    error_count.desc(),
                )
                .limit(limit),
            )

            cards: list[ProblemCard] = []
            for row in result.all():
                total = int(row.total_reviews or 0)
                errors = int(row.errors or 0)
                error_rate = round(errors / total, 4) if total else 0.0
                cards.append(
                    ProblemCard(
                        card_id=UUID(row.card_id),
                        term=row.term,
                        translation=row.translation,
                        lapses=int(row.lapses),
                        state=CardState(row.state),
                        error_rate=error_rate,
                        total_reviews=total,
                        last_reviewed_at=row.last_reviewed_at,
                    ),
                )
            return cards
