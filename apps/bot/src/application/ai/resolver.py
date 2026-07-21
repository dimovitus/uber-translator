"""Resolve AI provider for a user."""

from uuid import UUID

from application.ai.service import AIEngineService
from config import Settings
from domain.entities import UserSettings
from domain.value_objects.ai_provider import AIProviderKind
from infrastructure.ai.base import AIProvider
from infrastructure.ai.factory import create_user_ai_provider


def resolve_ai_provider(
    user_settings: UserSettings | None,
    app_settings: Settings,
) -> AIProvider | None:
    if user_settings is None:
        return None

    provider_id = user_settings.ai_provider
    if not provider_id or provider_id == AIProviderKind.DEFAULT:
        return None

    return create_user_ai_provider(user_settings, app_settings)


async def get_ai_engine_for_user(
    user_id: UUID,
    *,
    settings_repo,
    app_settings: Settings,
) -> AIEngineService | None:
    user_settings = await settings_repo.find_by_user_id(user_id)
    provider = resolve_ai_provider(user_settings, app_settings)
    if provider is None:
        return None
    return AIEngineService(provider)
