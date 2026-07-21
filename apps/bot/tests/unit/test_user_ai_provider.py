"""Tests for user AI provider factory."""

from uuid import uuid4

from domain.entities import UserSettings
from domain.services.ai_profiles import save_profile
from domain.value_objects.ai_provider import AIConnectionProfile, AIProviderKind
from infrastructure.ai.factory import create_user_ai_provider


class AppSettings:
    ai_timeout_sec = 5.0
    openai_base_url = "https://api.openai.com/v1"


def _base_settings(**overrides) -> UserSettings:
    data = {
        "user_id": uuid4(),
        "ui_language": "ru",
        "native_language": "ru",
        "learning_language": "en",
        "daily_new_limit": 20,
        "daily_review_limit": 100,
        "reminders_enabled": True,
        "timezone": "UTC",
        "reminder_time": "09:00",
    }
    data.update(overrides)
    return UserSettings(**data)


def test_create_user_ollama_without_api_key():
    settings = _base_settings(ai_provider=AIProviderKind.OLLAMA)
    save_profile(
        settings,
        AIProviderKind.OLLAMA,
        AIConnectionProfile(model="llama3.2", base_url="http://localhost:11434/v1"),
    )
    provider = create_user_ai_provider(settings, AppSettings())
    assert provider is not None


def test_create_user_gemini_requires_key():
    settings = _base_settings(ai_provider=AIProviderKind.GEMINI)
    assert create_user_ai_provider(settings, AppSettings()) is None


def test_profiles_keep_separate_keys():
    settings = _base_settings(ai_provider=AIProviderKind.GEMINI)
    save_profile(settings, AIProviderKind.GEMINI, AIConnectionProfile(api_key="gemini-key", model="gemini-2.0-flash"))
    save_profile(settings, AIProviderKind.OPENAI, AIConnectionProfile(api_key="openai-key", model="gpt-4o-mini"))

    settings.ai_provider = AIProviderKind.OPENAI
    provider = create_user_ai_provider(settings, AppSettings())
    assert provider is not None

    settings.ai_provider = AIProviderKind.GEMINI
    provider = create_user_ai_provider(settings, AppSettings())
    assert provider is not None
