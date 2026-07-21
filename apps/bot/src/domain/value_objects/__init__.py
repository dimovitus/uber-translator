"""Domain value objects."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguagePair:
    source: str
    target: str


@dataclass(frozen=True)
class SRSGrade:
    value: int  # 0=Again, 1=Hard, 2=Good, 3=Easy


@dataclass(frozen=True)
class Answer:
    text: str
    is_correct: bool
