"""Review-related value objects."""

from enum import IntEnum


class ReviewGrade(IntEnum):
    AGAIN = 0
    HARD = 1
    GOOD = 2
    EASY = 3

    @classmethod
    def is_success(cls, grade: int) -> bool:
        return grade >= cls.GOOD
