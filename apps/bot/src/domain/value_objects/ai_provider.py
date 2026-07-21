"""AI provider catalog for user-configurable connections."""

from dataclasses import dataclass
from enum import StrEnum


class AIProviderKind(StrEnum):
    DEFAULT = "default"
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    GROQ = "groq"
    MISTRAL = "mistral"
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"


@dataclass
class AIConnectionProfile:
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


@dataclass(frozen=True)
class AIProviderSpec:
    id: str
    label: str
    default_model: str
    default_base_url: str | None = None
    api_key_required: bool = True
    base_url_editable: bool = False
    openai_compatible: bool = False


AI_PROVIDER_CATALOG: dict[str, AIProviderSpec] = {
    AIProviderKind.DEFAULT: AIProviderSpec(
        id=AIProviderKind.DEFAULT,
        label="По умолчанию (бот)",
        default_model="",
        api_key_required=False,
    ),
    AIProviderKind.GEMINI: AIProviderSpec(
        id=AIProviderKind.GEMINI,
        label="Google Gemini",
        default_model="gemini-2.0-flash",
    ),
    AIProviderKind.OPENAI: AIProviderSpec(
        id=AIProviderKind.OPENAI,
        label="OpenAI (GPT)",
        default_model="gpt-4o-mini",
        default_base_url="https://api.openai.com/v1",
        openai_compatible=True,
    ),
    AIProviderKind.ANTHROPIC: AIProviderSpec(
        id=AIProviderKind.ANTHROPIC,
        label="Anthropic (Claude)",
        default_model="claude-3-5-haiku-latest",
        default_base_url="https://api.anthropic.com",
    ),
    AIProviderKind.DEEPSEEK: AIProviderSpec(
        id=AIProviderKind.DEEPSEEK,
        label="DeepSeek",
        default_model="deepseek-chat",
        default_base_url="https://api.deepseek.com/v1",
        openai_compatible=True,
    ),
    AIProviderKind.GROQ: AIProviderSpec(
        id=AIProviderKind.GROQ,
        label="Groq",
        default_model="llama-3.3-70b-versatile",
        default_base_url="https://api.groq.com/openai/v1",
        openai_compatible=True,
    ),
    AIProviderKind.MISTRAL: AIProviderSpec(
        id=AIProviderKind.MISTRAL,
        label="Mistral AI",
        default_model="mistral-small-latest",
        default_base_url="https://api.mistral.ai/v1",
        openai_compatible=True,
    ),
    AIProviderKind.OLLAMA: AIProviderSpec(
        id=AIProviderKind.OLLAMA,
        label="Ollama (локально)",
        default_model="llama3.2",
        default_base_url="http://localhost:11434/v1",
        api_key_required=False,
        base_url_editable=True,
        openai_compatible=True,
    ),
    AIProviderKind.LMSTUDIO: AIProviderSpec(
        id=AIProviderKind.LMSTUDIO,
        label="LM Studio (локально)",
        default_model="local-model",
        default_base_url="http://localhost:1234/v1",
        api_key_required=False,
        base_url_editable=True,
        openai_compatible=True,
    ),
}


def get_provider_spec(provider_id: str | None) -> AIProviderSpec | None:
    if not provider_id:
        return None
    return AI_PROVIDER_CATALOG.get(provider_id)


def list_user_providers() -> list[AIProviderSpec]:
    return [
        spec for spec in AI_PROVIDER_CATALOG.values() if spec.id != AIProviderKind.DEFAULT
    ]
