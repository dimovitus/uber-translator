"""Review log repository."""

from uuid import UUID

from sqlalchemy import select

from domain.entities import ReviewLog
from infrastructure.persistence.mappers import to_review_log
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import ReviewLogModel


class ReviewLogRepository(BaseRepository):
    async def insert(self, log: ReviewLog) -> ReviewLog:
        model = ReviewLogModel(
            id=str(log.id),
            user_id=str(log.user_id),
            card_id=str(log.card_id),
            session_id=str(log.session_id) if log.session_id else None,
            grade=log.grade,
            response_time_ms=log.response_time_ms,
            stability_before=log.stability_before,
            stability_after=log.stability_after,
            reviewed_at=log.reviewed_at,
        )

        async with self._session_factory() as session:
            session.add(model)
            await session.commit()
            await session.refresh(model)
            return to_review_log(model)

    async def find_by_session(self, session_id: UUID) -> list[ReviewLog]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ReviewLogModel)
                .where(ReviewLogModel.session_id == str(session_id))
                .order_by(ReviewLogModel.reviewed_at.asc()),
            )
            return [to_review_log(model) for model in result.scalars().all()]
