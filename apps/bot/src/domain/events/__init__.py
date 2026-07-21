"""Domain events."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class DomainEvent:
    occurred_at: datetime


@dataclass(frozen=True)
class CardReviewedEvent(DomainEvent):
    user_id: UUID
    card_id: UUID
    grade: int


@dataclass(frozen=True)
class StreakUpdatedEvent(DomainEvent):
    user_id: UUID
    current_streak: int


@dataclass(frozen=True)
class DeckImportedEvent(DomainEvent):
    user_id: UUID
    deck_id: UUID
    card_count: int
