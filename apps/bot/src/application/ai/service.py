"""AI engine application service."""

from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
    AIWordContext,
    WordEntry,
)
from domain.ports.ai import IAIProvider


class AIEngineService:
    """Generates learning content for words using an AI provider."""

    def __init__(self, provider: IAIProvider) -> None:
        self._provider = provider

    async def examples(self, word: WordEntry | AIWordContext) -> AIExamplesResult:
        return await self._provider.examples(self._to_context(word))

    async def explanation(self, word: WordEntry | AIWordContext) -> AIExplanationResult:
        return await self._provider.explanation(self._to_context(word))

    async def mnemonic(self, word: WordEntry | AIWordContext) -> AIMnemonicResult:
        return await self._provider.mnemonic(self._to_context(word))

    async def similar_words(self, word: WordEntry | AIWordContext) -> AISimilarWordsResult:
        return await self._provider.similar_words(self._to_context(word))

    async def idioms(self, word: WordEntry | AIWordContext) -> AIIdiomsResult:
        return await self._provider.idioms(self._to_context(word))

    @staticmethod
    def _to_context(word: WordEntry | AIWordContext) -> AIWordContext:
        if isinstance(word, AIWordContext):
            return word
        return AIWordContext(
            term=word.term,
            translation=word.translation,
        )
