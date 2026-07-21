"""Unit tests for AIEngineService."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from application.ai.service import AIEngineService
from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
    AIWordContext,
    WordEntry,
)


class FakeAIProvider:
    name = "fake"

    async def examples(self, context: AIWordContext) -> AIExamplesResult:
        return AIExamplesResult(examples=[f"Example with {context.term}."], provider=self.name)

    async def explanation(self, context: AIWordContext) -> AIExplanationResult:
        return AIExplanationResult(text=f"Explanation for {context.term}", provider=self.name)

    async def mnemonic(self, context: AIWordContext) -> AIMnemonicResult:
        return AIMnemonicResult(text=f"Mnemonic for {context.term}", provider=self.name)

    async def similar_words(self, context: AIWordContext) -> AISimilarWordsResult:
        return AISimilarWordsResult(words=["hi", "hey"], provider=self.name)

    async def idioms(self, context: AIWordContext) -> AIIdiomsResult:
        return AIIdiomsResult(idioms=[], provider=self.name)


def _entry() -> WordEntry:
    now = datetime.now(UTC)
    return WordEntry(
        id=uuid4(),
        deck_id=uuid4(),
        deck_name="Test",
        term="hello",
        translation="привет",
        tags=[],
        example_sentence=None,
        phonetic=None,
        audio_url=None,
        created_at=now,
    )


@pytest.mark.asyncio
async def test_ai_engine_service_delegates():
    service = AIEngineService(FakeAIProvider())
    word = _entry()

    examples = await service.examples(word)
    explanation = await service.explanation(word)
    mnemonic = await service.mnemonic(word)
    similar = await service.similar_words(word)
    idioms = await service.idioms(word)

    assert "hello" in examples.examples[0]
    assert "hello" in explanation.text
    assert "hello" in mnemonic.text
    assert similar.words == ["hi", "hey"]
    assert idioms.provider == "fake"
