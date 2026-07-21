"""Unit tests for TranslationService and translator factory."""

import pytest

from application.translation.service import TranslationService
from config import Settings
from domain.entities import TranslationResult
from infrastructure.translation.factory import create_translator
from infrastructure.translation.errors import TranslatorNotConfiguredError


class FakeTranslator:
    name = "fake"

    def __init__(self) -> None:
        self.calls = 0

    async def translate(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        self.calls += 1
        return TranslationResult(
            term=text,
            translation=f"{text}-{target_lang}",
            source_lang=source_lang,
            target_lang=target_lang,
            provider=self.name,
        )


@pytest.mark.asyncio
async def test_translation_service_cache():
    fake = FakeTranslator()
    service = TranslationService(fake, cache_ttl_sec=60)

    first = await service.translate_with_cache("hello", "en", "ru")
    second = await service.translate_with_cache("hello", "en", "ru")

    assert first.translation == "hello-ru"
    assert second.translation == "hello-ru"
    assert fake.calls == 1


def test_create_google_translator(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("TRANSLATOR_PROVIDER", "google")
    settings = Settings()
    translator = create_translator(settings)
    assert translator.name == "google"


def test_create_libre_translator_requires_url(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("TRANSLATOR_PROVIDER", "libre")
    settings = Settings()
    with pytest.raises(TranslatorNotConfiguredError):
        create_translator(settings)


def test_create_gemini_translator(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("TRANSLATOR_PROVIDER", "gemini")
    settings = Settings()
    translator = create_translator(settings)
    assert translator.name == "gemini"
