"""Google Translate adapter (free endpoint via httpx)."""

import httpx

from domain.entities import TranslationResult
from infrastructure.logging import get_logger
from infrastructure.translation.base import Translator
from infrastructure.translation.errors import TranslationError

logger = get_logger(__name__)


class GoogleTranslator(Translator):
    name = "google"

    BASE_URL = "https://translate.googleapis.com/translate_a/single"

    def __init__(self, *, timeout_sec: float = 10.0) -> None:
        self._timeout_sec = timeout_sec

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        source = self.normalize_lang(source_lang)
        target = self.normalize_lang(target_lang)

        if not text.strip():
            raise TranslationError("Text to translate is empty")
        if target == "auto":
            raise TranslationError("Target language cannot be 'auto'")

        params = {
            "client": "gtx",
            "sl": source,
            "tl": target,
            "dt": "t",
            "q": text,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                response = await client.get(self.BASE_URL, params=params)
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            logger.error("Google Translate HTTP error", exc_info=exc)
            raise TranslationError("Google Translate request failed") from exc
        except ValueError as exc:
            logger.error("Google Translate invalid response", exc_info=exc)
            raise TranslationError("Google Translate returned invalid response") from exc

        translated_text = self._extract_translation(payload)
        detected = self._extract_detected_language(payload, source)

        return TranslationResult(
            term=text,
            translation=translated_text,
            source_lang=detected,
            target_lang=target,
            provider=self.name,
            detected_language=detected if source == "auto" else None,
        )

    @staticmethod
    def _extract_translation(payload: list) -> str:
        try:
            segments = payload[0]
            return "".join(part[0] for part in segments if part and part[0])
        except (IndexError, TypeError) as exc:
            raise TranslationError("Failed to parse Google Translate response") from exc

    @staticmethod
    def _extract_detected_language(payload: list, source: str) -> str:
        if source != "auto":
            return source
        try:
            detected = payload[2]
            if isinstance(detected, str) and detected:
                return Translator.normalize_lang(detected)
        except (IndexError, TypeError):
            pass
        return "auto"
