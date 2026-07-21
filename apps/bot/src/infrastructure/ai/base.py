"""AI provider abstraction."""

from abc import ABC, abstractmethod

from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
    AIWordContext,
)


class AIProvider(ABC):
    """Base class for AI content providers."""

    name: str = "base"

    @abstractmethod
    async def examples(self, context: AIWordContext) -> AIExamplesResult: ...

    @abstractmethod
    async def explanation(self, context: AIWordContext) -> AIExplanationResult: ...

    @abstractmethod
    async def mnemonic(self, context: AIWordContext) -> AIMnemonicResult: ...

    @abstractmethod
    async def similar_words(self, context: AIWordContext) -> AISimilarWordsResult: ...

    @abstractmethod
    async def idioms(self, context: AIWordContext) -> AIIdiomsResult: ...
