"""Domain errors."""

from shared import BotError, NotFoundError


class DictionaryError(BotError):
    """Base dictionary error."""


class WordNotFoundError(NotFoundError, DictionaryError):
    """Word not found or not accessible."""


class ProgressNotFoundError(NotFoundError, DictionaryError):
    """Review progress not found for word."""


class DuplicateWordError(DictionaryError):
    """Word already exists in deck."""


class DuplicateDeckError(DictionaryError):
    """Deck with this name already exists for the user."""


class DeckNotFoundError(NotFoundError, DictionaryError):
    """Deck not found or not accessible."""


class ForbiddenError(DictionaryError):
    """User has no access to resource."""


class QuizError(BotError):
    """Base quiz error."""


class EmptyWordListError(QuizError):
    """Cannot generate quiz from empty word list."""


class StudyError(BotError):
    """Base study session error."""


class StudySessionNotFoundError(NotFoundError, StudyError):
    """Study session not found or not accessible."""


class EmptyDueCardsError(StudyError):
    """No cards are due for review."""


class UnknownQuizTypeError(QuizError):
    """Quiz type is not supported."""


class AIError(BotError):
    """Base AI error."""


class AIProviderNotConfiguredError(AIError):
    """AI provider is missing required configuration."""


class AIRequestError(AIError):
    """AI provider request failed."""


class AIResponseParseError(AIError):
    """AI provider returned an invalid response."""
