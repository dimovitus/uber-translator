"""Study session repository."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from domain.entities import StudySession
from infrastructure.persistence.mappers import to_study_session
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import StudySessionModel


class StudySessionRepository(BaseRepository):
    async def create(self, session_entity: StudySession) -> StudySession:
        model = StudySessionModel(
            id=str(session_entity.id),
            user_id=str(session_entity.user_id),
            deck_id=str(session_entity.deck_id),
            cards_reviewed=session_entity.cards_reviewed,
            cards_new=session_entity.cards_new,
            duration_sec=session_entity.duration_sec,
            started_at=session_entity.started_at,
            finished_at=session_entity.finished_at,
        )

        async with self._session_factory() as session:
            session.add(model)
            await session.commit()
            await session.refresh(model)
            return to_study_session(model)

    async def finish(self, session_id: UUID, duration_sec: int) -> StudySession:
        async with self._session_factory() as session:
            result = await session.execute(
                select(StudySessionModel).where(StudySessionModel.id == str(session_id)),
            )
            model = result.scalar_one_or_none()
            if model is None:
                raise ValueError(f"Study session not found: {session_id}")

            model.duration_sec = duration_sec
            model.finished_at = datetime.now(UTC)
            await session.commit()
            await session.refresh(model)
            return to_study_session(model)

    async def find_by_id(self, session_id: UUID) -> StudySession | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(StudySessionModel).where(StudySessionModel.id == str(session_id)),
            )
            model = result.scalar_one_or_none()
            return to_study_session(model) if model else None

    async def record_review(self, session_id: UUID, *, is_new: bool) -> None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(StudySessionModel).where(StudySessionModel.id == str(session_id)),
            )
            model = result.scalar_one_or_none()
            if model is None:
                raise ValueError(f"Study session not found: {session_id}")

            model.cards_reviewed += 1
            if is_new:
                model.cards_new += 1
            await session.commit()
