"""Deck use cases."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

from domain.entities import Deck
from domain.errors import DeckNotFoundError, DuplicateDeckError, ForbiddenError
from domain.ports import IDeckRepository, IUserSettingsRepository

DEFAULT_DECK_NAME = "Мой словарь"


class DeckService:
    def __init__(
        self,
        deck_repo: IDeckRepository,
        settings_repo: IUserSettingsRepository,
    ) -> None:
        self._deck_repo = deck_repo
        self._settings_repo = settings_repo

    async def list_decks(self, user_id: UUID) -> list[Deck]:
        return await self._deck_repo.find_by_user_id(user_id)

    async def create_deck(
        self,
        user_id: UUID,
        name: str,
        source_lang: str,
        target_lang: str,
    ) -> Deck:
        deck = Deck(
            id=uuid4(),
            user_id=user_id,
            name=name.strip(),
            source_lang=source_lang,
            target_lang=target_lang,
            is_public=False,
            card_count=0,
            created_at=datetime.now(UTC),
        )
        try:
            return await self._deck_repo.create(deck)
        except IntegrityError:
            existing = await self._deck_repo.find_by_name(user_id, deck.name)
            if existing is not None:
                raise DuplicateDeckError(f"Deck '{deck.name}' already exists") from None
            raise

    async def get_deck(self, user_id: UUID, deck_id: UUID) -> Deck:
        deck = await self._deck_repo.find_by_id(deck_id)
        if deck is None:
            raise DeckNotFoundError(f"Deck not found: {deck_id}")
        if deck.user_id != user_id:
            raise ForbiddenError("Deck belongs to another user")
        return deck

    async def get_or_create_default_deck(self, user_id: UUID) -> Deck:
        existing = await self._deck_repo.find_by_name(user_id, DEFAULT_DECK_NAME)
        if existing:
            return existing

        settings = await self._settings_repo.find_by_user_id(user_id)
        source_lang = settings.native_language if settings else "ru"
        target_lang = settings.learning_language if settings else "en"

        try:
            return await self.create_deck(
                user_id,
                DEFAULT_DECK_NAME,
                source_lang,
                target_lang,
            )
        except DuplicateDeckError:
            existing = await self._deck_repo.find_by_name(user_id, DEFAULT_DECK_NAME)
            if existing is not None:
                return existing
            raise

    async def delete_deck(self, user_id: UUID, deck_id: UUID) -> None:
        await self.get_deck(user_id, deck_id)
        await self._deck_repo.delete(deck_id)
