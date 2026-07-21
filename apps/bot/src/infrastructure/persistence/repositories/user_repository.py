"""User repository."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from domain.entities import User
from infrastructure.persistence.mappers import to_user
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import UserModel, UserSettingsModel, UserStatsModel
from shared.defaults import DEFAULT_DAILY_NEW_LIMIT, DEFAULT_DAILY_REVIEW_LIMIT, DEFAULT_REMINDER_TIME


class UserRepository(BaseRepository):
    async def find_by_telegram_id(self, telegram_id: int) -> User | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserModel).where(UserModel.telegram_id == telegram_id),
            )
            model = result.scalar_one_or_none()
            return to_user(model) if model else None

    async def find_by_id(self, user_id: UUID) -> User | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserModel).where(UserModel.id == str(user_id)),
            )
            model = result.scalar_one_or_none()
            return to_user(model) if model else None

    async def create(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
    ) -> User:
        now = datetime.now(UTC)
        model = UserModel(
            id=str(uuid4()),
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            locale="ru",
            created_at=now,
            last_active_at=now,
        )

        async with self._session_factory() as session:
            session.add(model)
            await session.commit()
            await session.refresh(model)
            return to_user(model)

    async def register(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        *,
        locale: str,
    ) -> tuple[User, bool]:
        existing = await self.find_by_telegram_id(telegram_id)
        if existing is not None:
            return existing, False

        now = datetime.now(UTC)
        user_id = str(uuid4())
        user_model = UserModel(
            id=user_id,
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            locale=locale,
            created_at=now,
            last_active_at=now,
        )
        settings_model = UserSettingsModel(
            user_id=user_id,
            ui_language=locale,
            native_language=locale,
            learning_language="en",
            daily_new_limit=DEFAULT_DAILY_NEW_LIMIT,
            daily_review_limit=DEFAULT_DAILY_REVIEW_LIMIT,
            reminders_enabled=True,
            timezone="UTC",
            reminder_time=DEFAULT_REMINDER_TIME,
        )
        stats_model = UserStatsModel(user_id=user_id)

        async with self._session_factory() as session:
            session.add_all([user_model, settings_model, stats_model])
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                result = await session.execute(
                    select(UserModel).where(UserModel.telegram_id == telegram_id),
                )
                model = result.scalar_one()
                return to_user(model), False

            await session.refresh(user_model)
            return to_user(user_model), True

    async def update_last_active(self, user_id: UUID) -> None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserModel).where(UserModel.id == str(user_id)),
            )
            model = result.scalar_one_or_none()
            if model is None:
                return
            model.last_active_at = datetime.now(UTC)
            await session.commit()
