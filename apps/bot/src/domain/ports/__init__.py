"""Domain port interfaces (repository & provider contracts)."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from domain.entities import (
    Card,
    CardProgress,
    Deck,
    ReviewLog,
    StudySession,
    Tag,
    TranslationResult,
    User,
    UserSettings,
    UserStats,
    WordEntry,
)


class IUserRepository(Protocol):
    async def find_by_telegram_id(self, telegram_id: int) -> User | None: ...

    async def find_by_id(self, user_id: UUID) -> User | None: ...

    async def create(self, telegram_id: int, username: str | None, first_name: str | None) -> User: ...

    async def register(
        self,
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        *,
        locale: str,
    ) -> tuple[User, bool]: ...

    async def update_last_active(self, user_id: UUID) -> None: ...


class IUserSettingsRepository(Protocol):
    async def find_by_user_id(self, user_id: UUID) -> UserSettings | None: ...

    async def find_reminder_enabled(self) -> list[UserSettings]: ...

    async def upsert(self, settings: UserSettings) -> UserSettings: ...


class INotificationLogRepository(Protocol):
    async def was_sent(self, user_id: UUID, notification_type: str, local_date: str) -> bool: ...

    async def log_sent(
        self,
        user_id: UUID,
        notification_type: str,
        local_date: str,
        sent_at: datetime,
    ) -> None: ...

    async def try_log_sent(
        self,
        user_id: UUID,
        notification_type: str,
        local_date: str,
        sent_at: datetime,
    ) -> bool: ...


class IUserStatsRepository(Protocol):
    async def find_by_user_id(self, user_id: UUID) -> UserStats | None: ...

    async def upsert(self, stats: UserStats) -> UserStats: ...


class IDeckRepository(Protocol):
    async def find_by_user_id(self, user_id: UUID) -> list[Deck]: ...

    async def find_by_id(self, deck_id: UUID) -> Deck | None: ...

    async def find_by_name(self, user_id: UUID, name: str) -> Deck | None: ...

    async def create(self, deck: Deck) -> Deck: ...

    async def delete(self, deck_id: UUID) -> None: ...


class ICardRepository(Protocol):
    async def find_by_deck_id(self, deck_id: UUID) -> list[Card]: ...

    async def find_by_id(self, card_id: UUID) -> Card | None: ...

    async def find_by_id_for_user(self, user_id: UUID, card_id: UUID) -> Card | None: ...

    async def find_by_term_in_deck(self, deck_id: UUID, term: str) -> Card | None: ...

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        deck_id: UUID | None = None,
        tag: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Card]: ...

    async def search(
        self,
        user_id: UUID,
        query: str,
        *,
        deck_id: UUID | None = None,
        limit: int = 50,
    ) -> list[Card]: ...

    async def create(self, card: Card) -> Card: ...

    async def create_with_progress(self, card: Card, progress: CardProgress) -> Card: ...

    async def delete(self, card_id: UUID) -> None: ...

    async def delete_for_user(self, user_id: UUID, card_id: UUID) -> bool: ...


class ITagRepository(Protocol):
    async def find_by_user_id(self, user_id: UUID) -> list[Tag]: ...

    async def find_or_create(self, user_id: UUID, name: str) -> Tag: ...

    async def get_tags_for_card(self, card_id: UUID) -> list[Tag]: ...

    async def add_tags_to_card(self, user_id: UUID, card_id: UUID, tag_ids: list[UUID]) -> None: ...

    async def remove_tags_from_card(self, user_id: UUID, card_id: UUID, tag_names: list[str]) -> None: ...

    async def set_card_tags(self, user_id: UUID, card_id: UUID, tag_ids: list[UUID]) -> None: ...


class ICardProgressRepository(Protocol):
    async def find_due_cards(self, user_id: UUID, limit: int) -> list[CardProgress]: ...

    async def count_due_cards(self, user_id: UUID) -> int: ...

    async def find_by_user_and_card(self, user_id: UUID, card_id: UUID) -> CardProgress | None: ...

    async def find_by_user_and_cards(
        self,
        user_id: UUID,
        card_ids: list[UUID],
    ) -> dict[UUID, CardProgress]: ...

    async def find_learned_card_ids(self, user_id: UUID) -> set[UUID]: ...

    async def upsert(self, progress: CardProgress) -> CardProgress: ...

    async def save_review(self, progress: CardProgress, log: ReviewLog) -> CardProgress: ...


class IReviewLogRepository(Protocol):
    async def insert(self, log: ReviewLog) -> ReviewLog: ...

    async def find_by_session(self, session_id: UUID) -> list[ReviewLog]: ...


class IStudySessionRepository(Protocol):
    async def create(self, session: StudySession) -> StudySession: ...

    async def find_by_id(self, session_id: UUID) -> StudySession | None: ...

    async def record_review(self, session_id: UUID, *, is_new: bool) -> None: ...

    async def finish(self, session_id: UUID, duration_sec: int) -> StudySession: ...


class ITranslationProvider(Protocol):
    async def translate(
        self,
        term: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult: ...


class ICache(Protocol):
    async def get(self, key: str) -> str | None: ...

    async def set(self, key: str, value: str, ttl_sec: int | None = None) -> None: ...

    async def delete(self, key: str) -> None: ...
