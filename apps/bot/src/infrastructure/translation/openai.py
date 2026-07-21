"""OpenAI translation adapter."""

import httpx

from domain.entities import TranslationResult
from infrastructure.logging import get_logger
from infrastructure.translation.base import Translator
from infrastructure.translation.errors import TranslationError, TranslatorNotConfiguredError

logger = get_logger(__name__)


class OpenAITranslator(Translator):
    name = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        *,
        timeout_sec: float = 10.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout_sec = timeout_sec

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        if not self._api_key:
            raise TranslatorNotConfiguredError("OPENAI_API_KEY is required for OpenAITranslator")
        if not text.strip():
            raise TranslationError("Text to translate is empty")

        source = self.normalize_lang(source_lang)
        target = self.normalize_lang(target_lang)
        if target == "auto":
            raise TranslationError("Target language cannot be 'auto'")

        system_prompt = (
            "You are a translation engine. Return only the translated text, "
            "without quotes or explanations."
        )
        user_prompt = f"Translate from {source} to {target}:\n{text}"

        try:
            async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": self._model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.2,
                    },
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            logger.error("OpenAI translate HTTP error", exc_info=exc)
            raise TranslationError("OpenAI translation request failed") from exc

        try:
            translated = data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise TranslationError("OpenAI returned invalid translation response") from exc

        return TranslationResult(
            term=text,
            translation=translated,
            source_lang=source,
            target_lang=target,
            provider=self.name,
            detected_language=source if source == "auto" else None,
        )
