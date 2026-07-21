"""Quiz-related value objects."""

from enum import StrEnum


class QuizType(StrEnum):
    MULTIPLE_CHOICE = "multiple_choice"
    REVERSE_CHOICE = "reverse_choice"
    TRUE_FALSE = "true_false"
    TYPING = "typing"
    REVERSE = "reverse_translation"
    AUDIO = "audio"
    CONTEXT = "context"

    @classmethod
    def all(cls) -> list["QuizType"]:
        return list(cls)

    @classmethod
    def game_types(cls) -> list["QuizType"]:
        return [
            cls.MULTIPLE_CHOICE,
            cls.REVERSE_CHOICE,
            cls.TRUE_FALSE,
            cls.TYPING,
            cls.REVERSE,
            cls.CONTEXT,
            cls.AUDIO,
        ]
