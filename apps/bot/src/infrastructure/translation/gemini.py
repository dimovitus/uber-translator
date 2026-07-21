"""Google Gemini translation adapter."""

import httpx

from domain.entities import TranslationResult
from infrastructure.logging import get_logger
from infrastructure.translation.base import Translator
from infrastructure.translation.errors import TranslationError, TranslatorNotConfiguredError

logger = get_logger(__name__)


class GeminiTranslator(Translator):
    name = "gemini"

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-2.0-flash",
        *,
        timeout_sec: float = 10.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_sec = timeout_sec

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        if not self._api_key:
            raise TranslatorNotConfiguredError("GEMINI_API_KEY is required for GeminiTranslator")
        if not text.strip():
            raise TranslationError("Text to translate is empty")

        source = self.normalize_lang(source_lang)
        target = self.normalize_lang(target_lang)
        if target == "auto":
            raise TranslationError("Target language cannot be 'auto'")

        prompt = (
            f"Translate the following text from {source} to {target}. "
            "Return only the translation without quotes or explanations.\n\n"
            f"{text}"
        )
        url = f"{self.BASE_URL}/{self._model}:generateContent"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}

        try:
            async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                response = await client.post(
                    url,
                    params={"key": self._api_key},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            logger.error("Gemini translate HTTP error", exc_info=exc)
            raise TranslationError("Gemini translation request failed") from exc

        try:
            translated = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise TranslationError("Gemini returned invalid translation response") from exc

        return TranslationResult(
            term=text,
            translation=translated,
            source_lang=source,
            target_lang=target,
            provider=self.name,
            detected_language=source if source == "auto" else None,
        )
