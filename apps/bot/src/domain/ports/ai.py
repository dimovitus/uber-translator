"""AI provider port."""

from typing import Protocol

from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
    AIWordContext,
)


class IAIProvider(Protocol):
    name: str

    async def examples(self, context: AIWordContext) -> AIExamplesResult: ...

    async def explanation(self, context: AIWordContext) -> AIExplanationResult: ...

    async def mnemonic(self, context: AIWordContext) -> AIMnemonicResult: ...

    async def similar_words(self, context: AIWordContext) -> AISimilarWordsResult: ...

    async def idioms(self, context: AIWordContext) -> AIIdiomsResult: ...
