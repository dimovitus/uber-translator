"""Shared utilities, errors, constants."""

from enum import StrEnum


class BotError(Exception):
    """Base application error."""


class NotFoundError(BotError):
    """Entity not found."""


class FSMState(StrEnum):
    IDLE = "idle"
    ADD_WORD = "add_word"
    ADD_TRANSLATION = "add_translation"
    CREATE_DECK = "create_deck"
    IMPORT_CSV = "import_csv"
    STUDY_SESSION = "study_session"
