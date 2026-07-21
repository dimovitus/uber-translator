"""Anthropic Claude AI provider."""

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


class AnthropicAIProvider(AIProvider):
    name = "anthropic"

    def __init__(
        self,
        api_key: str | None,
        *,
        model: str = "claude-3-5-haiku-latest",
        base_url: str = "https://api.anthropic.com",
        timeout_sec: float = 30.0,
    ) -> None:
        if not api_key:
            raise AIProviderNotConfiguredError("API key is required for AnthropicAIProvider")
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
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
        try:
            async with httpx.AsyncClient(timeout=self._timeout_sec) as client:
                response = await client.post(
                    f"{self._base_url}/v1/messages",
                    headers={
                        "x-api-key": self._api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": self._model,
                        "max_tokens": 1024,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            logger.error("Anthropic AI HTTP error", exc_info=exc)
            raise AIRequestError("Anthropic AI request failed") from exc

        try:
            blocks = data["content"]
            return "".join(block.get("text", "") for block in blocks if block.get("type") == "text")
        except (KeyError, TypeError) as exc:
            logger.error("Anthropic AI invalid response", exc_info=exc)
            raise AIRequestError("Anthropic AI returned invalid response") from exc
