"""Card progress repository."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select

from domain.entities import CardProgress, CardState, ReviewLog
from infrastructure.persistence.mappers import apply_card_progress, to_card_progress
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import CardProgressModel, ReviewLogModel


class CardProgressRepository(BaseRepository):
    async def find_due_cards(self, user_id: UUID, limit: int) -> list[CardProgress]:
        now = datetime.now(UTC)
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel)
                .where(
                    CardProgressModel.user_id == str(user_id),
                    CardProgressModel.due_at <= now,
                    CardProgressModel.state != CardState.LEARNED.value,
                )
                .order_by(CardProgressModel.due_at.asc())
                .limit(limit),
            )
            return [to_card_progress(model) for model in result.scalars().all()]

    async def count_due_cards(self, user_id: UUID) -> int:
        now = datetime.now(UTC)
        async with self._session_factory() as session:
            result = await session.execute(
                select(func.count())
                .select_from(CardProgressModel)
                .where(
                    CardProgressModel.user_id == str(user_id),
                    CardProgressModel.due_at <= now,
                    CardProgressModel.state != CardState.LEARNED.value,
                ),
            )
            return int(result.scalar_one())

    async def find_by_user_and_card(self, user_id: UUID, card_id: UUID) -> CardProgress | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel).where(
                    CardProgressModel.user_id == str(user_id),
                    CardProgressModel.card_id == str(card_id),
                ),
            )
            model = result.scalar_one_or_none()
            return to_card_progress(model) if model else None

    async def find_by_user_and_cards(
        self,
        user_id: UUID,
        card_ids: list[UUID],
    ) -> dict[UUID, CardProgress]:
        if not card_ids:
            return {}

        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel).where(
                    CardProgressModel.user_id == str(user_id),
                    CardProgressModel.card_id.in_([str(card_id) for card_id in card_ids]),
                ),
            )
            return {
                UUID(model.card_id): to_card_progress(model)
                for model in result.scalars().all()
            }

    async def find_learned_card_ids(self, user_id: UUID) -> set[UUID]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel.card_id).where(
                    CardProgressModel.user_id == str(user_id),
                    CardProgressModel.state == CardState.LEARNED.value,
                ),
            )
            return {UUID(card_id) for card_id in result.scalars().all()}

    async def upsert(self, progress: CardProgress) -> CardProgress:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel).where(
                    CardProgressModel.user_id == str(progress.user_id),
                    CardProgressModel.card_id == str(progress.card_id),
                ),
            )
            model = result.scalar_one_or_none()

            if model is None:
                model = CardProgressModel(
                    id=str(progress.id),
                    user_id=str(progress.user_id),
                    card_id=str(progress.card_id),
                )
                apply_card_progress(model, progress)
                session.add(model)
            else:
                apply_card_progress(model, progress)

            await session.commit()
            await session.refresh(model)
            return to_card_progress(model)

    async def save_review(self, progress: CardProgress, log: ReviewLog) -> CardProgress:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardProgressModel).where(
                    CardProgressModel.user_id == str(progress.user_id),
                    CardProgressModel.card_id == str(progress.card_id),
                ),
            )
            model = result.scalar_one_or_none()

            if model is None:
                model = CardProgressModel(
                    id=str(progress.id),
                    user_id=str(progress.user_id),
                    card_id=str(progress.card_id),
                )
                apply_card_progress(model, progress)
                session.add(model)
            else:
                apply_card_progress(model, progress)

            session.add(
                ReviewLogModel(
                    id=str(log.id),
                    user_id=str(log.user_id),
                    card_id=str(log.card_id),
                    session_id=str(log.session_id) if log.session_id else None,
                    grade=log.grade,
                    response_time_ms=log.response_time_ms,
                    stability_before=log.stability_before,
                    stability_after=log.stability_after,
                    reviewed_at=log.reviewed_at,
                ),
            )
            await session.commit()
            await session.refresh(model)
            return to_card_progress(model)
