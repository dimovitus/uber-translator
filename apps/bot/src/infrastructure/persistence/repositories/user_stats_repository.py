"""User stats repository."""

from uuid import UUID

from sqlalchemy import select

from domain.entities import UserStats
from infrastructure.persistence.mappers import apply_user_stats, to_user_stats
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import UserStatsModel


class UserStatsRepository(BaseRepository):
    async def find_by_user_id(self, user_id: UUID) -> UserStats | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserStatsModel).where(UserStatsModel.user_id == str(user_id)),
            )
            model = result.scalar_one_or_none()
            return to_user_stats(model) if model else None

    async def upsert(self, stats: UserStats) -> UserStats:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserStatsModel).where(UserStatsModel.user_id == str(stats.user_id)),
            )
            model = result.scalar_one_or_none()

            if model is None:
                model = UserStatsModel(user_id=str(stats.user_id))
                apply_user_stats(model, stats)
                session.add(model)
            else:
                apply_user_stats(model, stats)

            await session.commit()
            await session.refresh(model)
            return to_user_stats(model)
