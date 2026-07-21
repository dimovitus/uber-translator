"""AI provider factory."""

from config import Settings
from domain.entities import UserSettings
from domain.services.ai_profiles import get_active_profile
from domain.value_objects.ai_provider import AIConnectionProfile, AIProviderKind, get_provider_spec
from infrastructure.ai.anthropic import AnthropicAIProvider
from infrastructure.ai.base import AIProvider
from infrastructure.ai.gemini import GeminiAIProvider
from infrastructure.ai.openai import OpenAIAIProvider

SUPPORTED_PROVIDERS = {
    AIProviderKind.GEMINI,
    AIProviderKind.OPENAI,
    AIProviderKind.ANTHROPIC,
    AIProviderKind.DEEPSEEK,
    AIProviderKind.GROQ,
    AIProviderKind.MISTRAL,
    AIProviderKind.OLLAMA,
    AIProviderKind.LMSTUDIO,
}

_LOCAL_DUMMY_KEY = "local"


def create_user_ai_provider(
    user_settings: UserSettings,
    app_settings: Settings,
) -> AIProvider | None:
    provider_id = user_settings.ai_provider
    if not provider_id or provider_id == AIProviderKind.DEFAULT:
        return None

    profile = get_active_profile(user_settings)
    if profile is None:
        return None

    return create_ai_provider_from_profile(provider_id, profile, app_settings)


def create_ai_provider_from_profile(
    provider_id: str,
    profile: AIConnectionProfile,
    app_settings: Settings,
) -> AIProvider | None:
    spec = get_provider_spec(provider_id)
    if spec is None or provider_id not in SUPPORTED_PROVIDERS:
        return None

    model = (profile.model or spec.default_model).strip()
    base_url = (profile.base_url or spec.default_base_url or "").strip()
    api_key = (profile.api_key or "").strip()

    if spec.api_key_required and not api_key:
        return None

    if not spec.api_key_required and not api_key:
        api_key = _LOCAL_DUMMY_KEY

    timeout = app_settings.ai_timeout_sec

    if provider_id == AIProviderKind.GEMINI:
        return GeminiAIProvider(api_key, model=model, timeout_sec=timeout)

    if provider_id == AIProviderKind.ANTHROPIC:
        return AnthropicAIProvider(
            api_key,
            model=model,
            base_url=base_url or spec.default_base_url or "https://api.anthropic.com",
            timeout_sec=timeout,
        )

    if spec.openai_compatible:
        return OpenAIAIProvider(
            api_key,
            model=model,
            base_url=base_url or spec.default_base_url or "https://api.openai.com/v1",
            timeout_sec=timeout,
        )

    return None
