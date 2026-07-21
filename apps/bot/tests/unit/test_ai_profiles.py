"""Tests for AI profile storage helpers."""

from uuid import uuid4

from domain.entities import UserSettings
from domain.services.ai_profiles import (
    get_profile,
    list_configured_providers,
    parse_ai_profiles,
    save_profile,
    serialize_ai_profiles,
)
from domain.value_objects.ai_provider import AIConnectionProfile, AIProviderKind


def test_parse_and_serialize_profiles():
    raw = serialize_ai_profiles(
        {
            AIProviderKind.GEMINI: AIConnectionProfile(api_key="abc", model="gemini-2.0-flash"),
        },
    )
    profiles = parse_ai_profiles(raw)
    assert profiles[AIProviderKind.GEMINI].api_key == "abc"


def test_list_configured_providers():
    settings = UserSettings(
        user_id=uuid4(),
        ui_language="ru",
        native_language="ru",
        learning_language="en",
        daily_new_limit=20,
        daily_review_limit=100,
        reminders_enabled=True,
        timezone="UTC",
        reminder_time="09:00",
        ai_provider=AIProviderKind.GEMINI,
    )
    save_profile(settings, AIProviderKind.GEMINI, AIConnectionProfile(api_key="key", model="gemini-2.0-flash"))
    save_profile(settings, AIProviderKind.OPENAI, AIConnectionProfile(model="gpt-4o-mini"))

    configured = list_configured_providers(settings)
    assert AIProviderKind.GEMINI in configured
    assert AIProviderKind.OPENAI not in configured
    assert get_profile(settings, AIProviderKind.OPENAI).model == "gpt-4o-mini"
