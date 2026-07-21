"""User settings repository."""

from uuid import UUID

from sqlalchemy import select

from domain.entities import UserSettings
from infrastructure.persistence.mappers import apply_user_settings, to_user_settings
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import UserSettingsModel


class UserSettingsRepository(BaseRepository):
    async def find_by_user_id(self, user_id: UUID) -> UserSettings | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserSettingsModel).where(UserSettingsModel.user_id == str(user_id)),
            )
            model = result.scalar_one_or_none()
            return to_user_settings(model) if model else None

    async def upsert(self, settings: UserSettings) -> UserSettings:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserSettingsModel).where(
                    UserSettingsModel.user_id == str(settings.user_id),
                ),
            )
            model = result.scalar_one_or_none()

            if model is None:
                model = UserSettingsModel(user_id=str(settings.user_id))
                apply_user_settings(model, settings)
                session.add(model)
            else:
                apply_user_settings(model, settings)

            await session.commit()
            await session.refresh(model)
            return to_user_settings(model)

    async def find_reminder_enabled(self) -> list[UserSettings]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(UserSettingsModel).where(UserSettingsModel.reminders_enabled.is_(True)),
            )
            return [to_user_settings(model) for model in result.scalars().all()]
