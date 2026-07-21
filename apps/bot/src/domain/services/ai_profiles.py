"""Helpers for per-provider AI connection profiles stored on user settings."""

from __future__ import annotations

import json
from typing import Any

from domain.entities import UserSettings
from domain.value_objects.ai_provider import AIConnectionProfile, AIProviderKind, get_provider_spec


def _profile_from_dict(data: dict[str, Any]) -> AIConnectionProfile:
    return AIConnectionProfile(
        api_key=data.get("api_key") or None,
        base_url=data.get("base_url") or None,
        model=data.get("model") or None,
    )


def _profile_to_dict(profile: AIConnectionProfile) -> dict[str, str | None]:
    return {
        "api_key": profile.api_key,
        "base_url": profile.base_url,
        "model": profile.model,
    }


def parse_ai_profiles(raw: str | None) -> dict[str, AIConnectionProfile]:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(provider_id): _profile_from_dict(values)
        for provider_id, values in data.items()
        if isinstance(values, dict)
    }


def serialize_ai_profiles(profiles: dict[str, AIConnectionProfile]) -> str:
    payload = {provider_id: _profile_to_dict(profile) for provider_id, profile in profiles.items()}
    return json.dumps(payload, ensure_ascii=False)


def ensure_profiles_migrated(settings: UserSettings) -> dict[str, AIConnectionProfile]:
    """Load profiles and merge legacy single-provider fields if present."""
    profiles = dict(settings.ai_profiles)
    if settings.ai_provider and settings.ai_provider not in profiles:
        legacy_key = settings.ai_api_key
        legacy_url = settings.ai_base_url
        legacy_model = settings.ai_model
        if legacy_key or legacy_url or legacy_model:
            profiles[settings.ai_provider] = AIConnectionProfile(
                api_key=legacy_key,
                base_url=legacy_url,
                model=legacy_model,
            )
    return profiles


def get_profile(settings: UserSettings, provider_id: str) -> AIConnectionProfile:
    profiles = ensure_profiles_migrated(settings)
    return profiles.get(provider_id, AIConnectionProfile())


def get_active_profile(settings: UserSettings) -> AIConnectionProfile | None:
    if not settings.ai_provider or settings.ai_provider == AIProviderKind.DEFAULT:
        return None
    return get_profile(settings, settings.ai_provider)


def save_profile(
    settings: UserSettings,
    provider_id: str,
    profile: AIConnectionProfile,
) -> None:
    profiles = ensure_profiles_migrated(settings)
    profiles[provider_id] = profile
    settings.ai_profiles = profiles


def delete_profile(settings: UserSettings, provider_id: str) -> None:
    profiles = ensure_profiles_migrated(settings)
    profiles.pop(provider_id, None)
    settings.ai_profiles = profiles


def list_configured_providers(settings: UserSettings) -> list[str]:
    profiles = ensure_profiles_migrated(settings)
    return [
        provider_id
        for provider_id, profile in profiles.items()
        if is_profile_ready(provider_id, profile)
    ]


def is_profile_ready(provider_id: str, profile: AIConnectionProfile) -> bool:
    spec = get_provider_spec(provider_id)
    if spec is None or provider_id == AIProviderKind.DEFAULT:
        return False
    if spec.api_key_required:
        return bool((profile.api_key or "").strip())
    return True
