"""User settings use cases."""

from uuid import UUID

from domain.entities import UserSettings
from domain.ports import IUserSettingsRepository
from domain.services.ai_profiles import (
    delete_profile,
    ensure_profiles_migrated,
    get_profile,
    is_profile_ready,
    list_configured_providers,
    save_profile,
)
from domain.value_objects.ai_provider import AIConnectionProfile, get_provider_spec


class SettingsService:
    def __init__(self, settings_repo: IUserSettingsRepository) -> None:
        self._settings_repo = settings_repo

    async def get(self, user_id: UUID) -> UserSettings | None:
        settings = await self._settings_repo.find_by_user_id(user_id)
        if settings is not None:
            ensure_profiles_migrated(settings)
        return settings

    async def toggle_reminders(self, user_id: UUID) -> UserSettings:
        settings = await self._require_settings(user_id)
        settings.reminders_enabled = not settings.reminders_enabled
        return await self._settings_repo.upsert(settings)

    async def update_languages(
        self,
        user_id: UUID,
        *,
        native_language: str,
        learning_language: str,
    ) -> UserSettings:
        settings = await self._require_settings(user_id)
        settings.native_language = native_language.strip()
        settings.learning_language = learning_language.strip()
        return await self._settings_repo.upsert(settings)

    async def activate_ai_provider(self, user_id: UUID, provider_id: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        spec = get_provider_spec(provider_id)
        if spec is None:
            raise ValueError(f"Unknown AI provider: {provider_id}")

        profile = get_profile(settings, provider_id)
        if not is_profile_ready(provider_id, profile):
            raise ValueError(f"Provider not configured: {provider_id}")

        settings.ai_provider = provider_id
        return await self._settings_repo.upsert(settings)

    async def deactivate_ai_provider(self, user_id: UUID) -> UserSettings:
        settings = await self._require_settings(user_id)
        settings.ai_provider = None
        return await self._settings_repo.upsert(settings)

    async def ensure_ai_profile(self, user_id: UUID, provider_id: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        spec = get_provider_spec(provider_id)
        if spec is None:
            raise ValueError(f"Unknown AI provider: {provider_id}")

        profile = get_profile(settings, provider_id)
        if not profile.model:
            save_profile(
                settings,
                provider_id,
                AIConnectionProfile(
                    api_key=profile.api_key,
                    base_url=profile.base_url or spec.default_base_url,
                    model=spec.default_model,
                ),
            )
            return await self._settings_repo.upsert(settings)
        return settings

    async def update_ai_api_key(self, user_id: UUID, provider_id: str, api_key: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        profile = get_profile(settings, provider_id)
        profile.api_key = api_key.strip() or None
        save_profile(settings, provider_id, profile)
        if is_profile_ready(provider_id, profile):
            settings.ai_provider = provider_id
        return await self._settings_repo.upsert(settings)

    async def update_ai_base_url(self, user_id: UUID, provider_id: str, base_url: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        profile = get_profile(settings, provider_id)
        profile.base_url = base_url.strip().rstrip("/") or None
        save_profile(settings, provider_id, profile)
        if is_profile_ready(provider_id, profile):
            settings.ai_provider = provider_id
        return await self._settings_repo.upsert(settings)

    async def update_ai_model(self, user_id: UUID, provider_id: str, model: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        profile = get_profile(settings, provider_id)
        profile.model = model.strip() or None
        save_profile(settings, provider_id, profile)
        if is_profile_ready(provider_id, profile):
            settings.ai_provider = provider_id
        return await self._settings_repo.upsert(settings)

    async def delete_ai_profile(self, user_id: UUID, provider_id: str) -> UserSettings:
        settings = await self._require_settings(user_id)
        delete_profile(settings, provider_id)
        if settings.ai_provider == provider_id:
            settings.ai_provider = None
        return await self._settings_repo.upsert(settings)

    def list_configured_ai_providers(self, settings: UserSettings) -> list[str]:
        return list_configured_providers(settings)

    async def _require_settings(self, user_id: UUID) -> UserSettings:
        settings = await self._settings_repo.find_by_user_id(user_id)
        if settings is None:
            raise ValueError(f"Settings not found for user: {user_id}")
        ensure_profiles_migrated(settings)
        return settings
