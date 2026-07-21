"""Translator abstraction."""

from abc import ABC, abstractmethod

from domain.entities import TranslationResult
from shared.lang import normalize_lang


class Translator(ABC):
    """Base class for all translation providers."""

    name: str = "base"

    @abstractmethod
    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        """Translate text from source_lang to target_lang.

        Use source_lang='auto' for auto-detection.
        """

    @staticmethod
    def normalize_lang(code: str) -> str:
        return normalize_lang(code)
