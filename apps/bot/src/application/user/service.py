"""User use cases."""

from uuid import UUID

from domain.entities import User, UserSettings, UserStats
from domain.ports import IUserRepository, IUserSettingsRepository, IUserStatsRepository
from shared.defaults import DEFAULT_DAILY_NEW_LIMIT, DEFAULT_DAILY_REVIEW_LIMIT, DEFAULT_REMINDER_TIME


class UserService:
    def __init__(
        self,
        user_repo: IUserRepository,
        settings_repo: IUserSettingsRepository,
        stats_repo: IUserStatsRepository,
    ) -> None:
        self._user_repo = user_repo
        self._settings_repo = settings_repo
        self._stats_repo = stats_repo

    async def get_or_create(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        *,
        locale: str = "ru",
    ) -> tuple[User, bool]:
        """Return user and True if newly registered."""
        existing = await self._user_repo.find_by_telegram_id(telegram_id)
        if existing:
            await self._user_repo.update_last_active(existing.id)
            await self._ensure_profile(existing.id, locale)
            return existing, False

        user, is_new = await self._user_repo.register(
            telegram_id,
            username,
            first_name,
            locale=locale,
        )
        await self._ensure_profile(user.id, locale)
        return user, is_new

    async def _ensure_profile(self, user_id: UUID, locale: str) -> None:
        settings = await self._settings_repo.find_by_user_id(user_id)
        if settings is None:
            await self._settings_repo.upsert(
                UserSettings(
                    user_id=user_id,
                    ui_language=locale,
                    native_language=locale,
                    learning_language="en",
                    daily_new_limit=DEFAULT_DAILY_NEW_LIMIT,
                    daily_review_limit=DEFAULT_DAILY_REVIEW_LIMIT,
                    reminders_enabled=True,
                    timezone="UTC",
                    reminder_time=DEFAULT_REMINDER_TIME,
                ),
            )

        stats = await self._stats_repo.find_by_user_id(user_id)
        if stats is None:
            await self._stats_repo.upsert(
                UserStats(
                    user_id=user_id,
                    current_streak=0,
                    longest_streak=0,
                    total_xp=0,
                    cards_learned=0,
                    last_study_date=None,
                ),
            )

    async def get_settings(self, user_id: UUID) -> UserSettings | None:
        return await self._settings_repo.find_by_user_id(user_id)
