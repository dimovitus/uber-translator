"""Google Gemini AI provider."""

import httpx

from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
    AIWordContext,
)
from infrastructure.ai.base import AIProvider
from infrastructure.ai.errors import AIProviderNotConfiguredError, AIRequestError
from infrastructure.ai.parsers import parse_examples_response, parse_idioms_list, parse_words_list
from infrastructure.ai.prompts import (
    examples_prompt,
    explanation_prompt,
    idioms_prompt,
    mnemonic_prompt,
    similar_words_prompt,
)
from infrastructure.logging import get_logger

logger = get_logger(__name__)


class GeminiAIProvider(AIProvider):
    name = "gemini"

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str | None,
        *,
        model: str = "gemini-2.0-flash",
        timeout_sec: float = 30.0,
    ) -> None:
        if not api_key:
            raise AIProviderNotConfiguredError("GEMINI_API_KEY is required for AI engine")
        self._api_key = api_key
        self._model = model
        self._timeout_sec = timeout_sec

    async def examples(self, context: AIWordContext) -> AIExamplesResult:
        text = await self._generate(examples_prompt(context))
        transcription, examples = parse_examples_response(text, limit=3)
        return AIExamplesResult(
            examples=examples,
            provider=self.name,
            transcription=transcription,
        )

    async def explanation(self, context: AIWordContext) -> AIExplanationResult:
        text = await self._generate(explanation_prompt(context))
        return AIExplanationResult(text=text.strip(), provider=self.name)

    async def mnemonic(self, context: AIWordContext) -> AIMnemonicResult:
        text = await self._generate(mnemonic_prompt(context))
        return AIMnemonicResult(text=text.strip(), provider=self.name)

    async def similar_words(self, context: AIWordContext) -> AISimilarWordsResult:
        text = await self._generate(similar_words_prompt(context))
        return AISimilarWordsResult(words=parse_words_list(text), provider=self.name)

    async def idioms(self, context: AIWordContext) -> AIIdiomsResult:
        text = await self._generate(idioms_prompt(context))
        return AIIdiomsResult(idioms=parse_idioms_list(text), provider=self.name)

    async def _generate(self, prompt: str) -> str:
        url = f"{self.BASE_URL}/{self._model}:generateContent"
        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}],
                },
            ],
        }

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
            logger.error("Gemini AI HTTP error", exc_info=exc)
            raise AIRequestError("Gemini AI request failed") from exc

        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            logger.error("Gemini AI invalid response", exc_info=exc)
            raise AIRequestError("Gemini AI returned invalid response") from exc
