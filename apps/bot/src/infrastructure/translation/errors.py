"""Translation errors."""

from shared import BotError


class TranslationError(BotError):
    """Translation request failed."""


class UnsupportedLanguageError(TranslationError):
    """Language pair is not supported."""


class TranslatorNotConfiguredError(TranslationError):
    """Selected translator is not configured."""
