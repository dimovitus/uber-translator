"""Translator factory — selects provider from settings."""

from config import Settings
from infrastructure.translation.base import Translator
from infrastructure.translation.errors import TranslatorNotConfiguredError
from infrastructure.translation.gemini import GeminiTranslator
from infrastructure.translation.google import GoogleTranslator
from infrastructure.translation.libre import LibreTranslator
from infrastructure.translation.openai import OpenAITranslator

SUPPORTED_PROVIDERS = {"google", "libre", "gemini", "openai"}


def create_translator(settings: Settings) -> Translator:
    provider = settings.translator_provider.lower()

    if provider not in SUPPORTED_PROVIDERS:
        raise TranslatorNotConfiguredError(
            f"Unknown translator provider: {settings.translator_provider}",
        )

    if provider == "google":
        return GoogleTranslator(timeout_sec=settings.translator_timeout_sec)

    if provider == "libre":
        if not settings.libretranslate_url:
            raise TranslatorNotConfiguredError("LIBRETRANSLATE_URL is required for libre provider")
        return LibreTranslator(
            settings.libretranslate_url,
            settings.libretranslate_api_key,
            timeout_sec=settings.translator_timeout_sec,
        )

    if provider == "gemini":
        return GeminiTranslator(
            settings.gemini_api_key,
            model=settings.gemini_model,
            timeout_sec=settings.translator_timeout_sec,
        )

    if provider == "openai":
        return OpenAITranslator(
            settings.openai_api_key,
            model=settings.openai_model,
            base_url=settings.openai_base_url,
            timeout_sec=settings.translator_timeout_sec,
        )

    raise TranslatorNotConfiguredError(f"Provider '{provider}' is not configured")
