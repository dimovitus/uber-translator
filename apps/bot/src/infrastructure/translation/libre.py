"""LibreTranslate adapter."""

import httpx

from domain.entities import TranslationResult
from infrastructure.logging import get_logger
from infrastructure.translation.base import Translator
from infrastructure.translation.errors import TranslationError

logger = get_logger(__name__)


class LibreTranslator(Translator):
    name = "libre"

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        *,
        timeout_sec: float = 10.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout_sec = timeout_sec

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        if not text.strip():
            raise TranslationError("Text to translate is empty")

        source = self.normalize_lang(source_lang)
        target = self.normalize_lang(target_lang)
        if target == "auto":
            raise TranslationError("Target language cannot be 'auto'")

        payload: dict[str, str] = {
            "q": text,
            "source": source,
            "target": target,
            "format": "text",
        }
        if self._api_key:
            payload["api_key"] = self._api_key

        try:
            async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                response = await client.post(f"{self._base_url}/translate", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            logger.error("LibreTranslate HTTP error", exc_info=exc)
            raise TranslationError("LibreTranslate request failed") from exc

        translated = data.get("translatedText")
        if not isinstance(translated, str) or not translated.strip():
            raise TranslationError("LibreTranslate returned empty translation")

        detected = data.get("detectedLanguage")
        resolved_source = self.normalize_lang(detected) if isinstance(detected, str) else source

        return TranslationResult(
            term=text,
            translation=translated.strip(),
            source_lang=resolved_source,
            target_lang=target,
            provider=self.name,
            detected_language=resolved_source if source == "auto" else None,
        )
