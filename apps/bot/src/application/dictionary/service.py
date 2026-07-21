"""Dictionary (vocabulary) use cases."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError

from application.deck.service import DeckService
from application.translation.service import TranslationService
from domain.entities import Card, CardProgress, CardState, Deck, Tag, WordEntry
from domain.errors import (
    DeckNotFoundError,
    DictionaryError,
    DuplicateWordError,
    ForbiddenError,
    WordNotFoundError,
)
from domain.factories import CardFactory
from domain.ports import (
    ICardProgressRepository,
    ICardRepository,
    IDeckRepository,
    ITagRepository,
    IUserSettingsRepository,
)
from infrastructure.translation.errors import TranslationError
from shared.lang import normalize_lang, orient_word_pair


class DictionaryService:
    def __init__(
        self,
        card_repo: ICardRepository,
        deck_repo: IDeckRepository,
        tag_repo: ITagRepository,
        progress_repo: ICardProgressRepository,
        settings_repo: IUserSettingsRepository,
        deck_service: DeckService,
        translation_service: TranslationService,
    ) -> None:
        self._card_repo = card_repo
        self._deck_repo = deck_repo
        self._tag_repo = tag_repo
        self._progress_repo = progress_repo
        self._settings_repo = settings_repo
        self._deck_service = deck_service
        self._translation_service = translation_service

    async def add_word(
        self,
        user_id: UUID,
        term: str,
        *,
        translation: str | None = None,
        tags: list[str] | None = None,
        deck_id: UUID | None = None,
        source_lang: str | None = None,
        target_lang: str | None = None,
    ) -> WordEntry:
        normalized_term = term.strip()
        if not normalized_term:
            raise ValueError("Term cannot be empty")

        deck = await self._resolve_deck(user_id, deck_id)

        resolved_translation = translation
        if not resolved_translation:
            try:
                resolved_translation = await self._auto_translate(normalized_term, deck)
            except TranslationError as exc:
                raise DictionaryError(
                    "Не удалось перевести слово. Укажите перевод вручную: слово — перевод",
                ) from exc

        settings = await self._settings_repo.find_by_user_id(deck.user_id)
        native = settings.native_language if settings else deck.source_lang
        learning = settings.learning_language if settings else deck.target_lang
        final_term, final_translation = orient_word_pair(
            normalized_term,
            resolved_translation.strip(),
            native=native,
            learning=learning,
        )

        if normalize_lang(final_term) == normalize_lang(final_translation):
            raise DictionaryError(
                "Не удалось перевести слово. Укажите перевод вручную: слово — перевод",
            )

        existing = await self._card_repo.find_by_term_in_deck(deck.id, final_term)
        if existing:
            raise DuplicateWordError(f"Word '{final_term}' already exists in deck")

        card = CardFactory.create(deck.id, final_term, final_translation)
        created = await self._create_card_with_progress(user_id, card, deck)

        tag_names = await self._apply_tags(created.id, user_id, tags or [])
        created.tags = tag_names
        return self._to_entry(created, deck)

    async def get_word(self, user_id: UUID, word_id: UUID) -> WordEntry:
        card = await self._card_repo.find_by_id_for_user(user_id, word_id)
        if card is None:
            raise WordNotFoundError(f"Word not found: {word_id}")

        deck = await self._deck_repo.find_by_id(card.deck_id)
        if deck is None:
            raise DeckNotFoundError(f"Deck not found for word: {word_id}")

        if not card.tags:
            tags = await self._tag_repo.get_tags_for_card(card.id)
            card.tags = [tag.name for tag in tags]

        return self._to_entry(card, deck)

    async def list_words(
        self,
        user_id: UUID,
        *,
        deck_id: UUID | None = None,
        tag: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[WordEntry]:
        if deck_id is not None:
            await self._deck_service.get_deck(user_id, deck_id)

        cards = await self._card_repo.list_for_user(
            user_id,
            deck_id=deck_id,
            tag=tag,
            limit=limit,
            offset=offset,
        )
        return await self._entries_from_cards(cards)

    async def delete_word(self, user_id: UUID, word_id: UUID) -> None:
        await self.get_word(user_id, word_id)
        deleted = await self._card_repo.delete_for_user(user_id, word_id)
        if not deleted:
            raise WordNotFoundError(f"Word not found: {word_id}")

    async def delete_word_by_term(
        self,
        user_id: UUID,
        term: str,
        *,
        deck_id: UUID | None = None,
    ) -> WordEntry:
        query = term.strip()
        if not query:
            raise ValueError("Term cannot be empty")

        matches = await self.search(user_id, query, limit=10)
        if deck_id is not None:
            matches = [entry for entry in matches if entry.deck_id == deck_id]

        if not matches:
            raise WordNotFoundError(f"Word not found: {query}")

        key = query.casefold()
        exact = [
            entry
            for entry in matches
            if entry.term.casefold() == key or entry.translation.casefold() == key
        ]

        if len(exact) == 1:
            entry = exact[0]
            await self.delete_word(user_id, entry.id)
            return entry

        if len(matches) == 1:
            entry = matches[0]
            await self.delete_word(user_id, entry.id)
            return entry

        sample = ", ".join(entry.term for entry in matches[:5])
        raise DictionaryError(
            f"Найдено несколько слов ({len(matches)}). Уточните запрос или выберите из списка /delete.\n"
            f"Например: {sample}",
        )

    async def add_tags(self, user_id: UUID, word_id: UUID, tags: list[str]) -> WordEntry:
        await self.get_word(user_id, word_id)
        await self._apply_tags(word_id, user_id, tags)
        return await self.get_word(user_id, word_id)

    async def remove_tags(self, user_id: UUID, word_id: UUID, tags: list[str]) -> WordEntry:
        await self.get_word(user_id, word_id)
        await self._tag_repo.remove_tags_from_card(user_id, word_id, tags)
        return await self.get_word(user_id, word_id)

    async def list_tags(self, user_id: UUID) -> list[Tag]:
        return await self._tag_repo.find_by_user_id(user_id)

    async def search(
        self,
        user_id: UUID,
        query: str,
        *,
        deck_id: UUID | None = None,
        limit: int = 50,
    ) -> list[WordEntry]:
        normalized = query.strip()
        if not normalized:
            return []

        if deck_id is not None:
            await self._deck_service.get_deck(user_id, deck_id)

        cards = await self._card_repo.search(
            user_id,
            normalized,
            deck_id=deck_id,
            limit=limit,
        )
        return await self._entries_from_cards(cards)

    async def _create_card_with_progress(self, user_id: UUID, card: Card, deck: Deck) -> Card:
        progress = CardProgress(
            id=uuid4(),
            user_id=user_id,
            card_id=card.id,
            state=CardState.NEW,
            stability=0.0,
            difficulty=0.0,
            interval_days=0,
            repetitions=0,
            lapses=0,
            due_at=card.created_at,
            last_reviewed_at=None,
        )
        try:
            return await self._card_repo.create_with_progress(card, progress)
        except IntegrityError as exc:
            raise DuplicateWordError(f"Word '{card.term}' already exists in deck") from exc

    async def _resolve_deck(self, user_id: UUID, deck_id: UUID | None) -> Deck:
        if deck_id is None:
            return await self._deck_service.get_or_create_default_deck(user_id)

        deck = await self._deck_repo.find_by_id(deck_id)
        if deck is None:
            raise DeckNotFoundError(f"Deck not found: {deck_id}")
        if deck.user_id != user_id:
            raise ForbiddenError("Deck belongs to another user")
        return deck

    async def _auto_translate(self, term: str, deck: Deck) -> str:
        settings = await self._settings_repo.find_by_user_id(deck.user_id)
        native = normalize_lang(settings.native_language if settings else deck.source_lang)
        learning = normalize_lang(settings.learning_language if settings else deck.target_lang)

        if native == learning:
            result = await self._translation_service.translate_with_cache(term, "auto", learning)
            return result.translation

        probe = await self._translation_service.translate_with_cache(term, "auto", learning)
        detected = normalize_lang(probe.detected_language or probe.source_lang or "auto")

        if detected == learning:
            target = native
        elif detected == native:
            return probe.translation
        else:
            target = native

        if normalize_lang(probe.target_lang) == target:
            translation = probe.translation
        else:
            result = await self._translation_service.translate_with_cache(term, "auto", target)
            translation = result.translation

        if normalize_lang(translation) == normalize_lang(term):
            alternate = learning if target == native else native
            if alternate != target:
                result = await self._translation_service.translate_with_cache(term, "auto", alternate)
                translation = result.translation

        return translation.strip()

    async def _resolve_languages(
        self,
        deck: Deck,
        source_lang: str | None,
        target_lang: str | None,
    ) -> tuple[str, str]:
        if source_lang and target_lang:
            return source_lang, target_lang

        settings = await self._settings_repo.find_by_user_id(deck.user_id)
        src = source_lang or deck.source_lang or (settings.native_language if settings else "auto")
        tgt = target_lang or deck.target_lang or (settings.learning_language if settings else "en")
        return src, tgt

    async def _apply_tags(self, card_id: UUID, user_id: UUID, tags: list[str]) -> list[str]:
        created_tags: list[Tag] = []
        for raw in tags:
            if not raw.strip():
                continue
            created_tags.append(await self._tag_repo.find_or_create(user_id, raw))

        if created_tags:
            await self._tag_repo.add_tags_to_card(user_id, card_id, [tag.id for tag in created_tags])

        all_tags = await self._tag_repo.get_tags_for_card(card_id)
        return [tag.name for tag in all_tags]

    async def _entries_from_cards(self, cards: list[Card]) -> list[WordEntry]:
        if not cards:
            return []

        deck_ids = {card.deck_id for card in cards}
        decks: dict[UUID, Deck] = {}
        for deck_id in deck_ids:
            deck = await self._deck_repo.find_by_id(deck_id)
            if deck:
                decks[deck_id] = deck

        entries: list[WordEntry] = []
        for card in cards:
            deck = decks.get(card.deck_id)
            if deck is None:
                continue
            entries.append(self._to_entry(card, deck))
        return entries

    @staticmethod
    def _to_entry(card: Card, deck: Deck) -> WordEntry:
        return WordEntry(
            id=card.id,
            deck_id=card.deck_id,
            deck_name=deck.name,
            term=card.term,
            translation=card.translation,
            tags=sorted(card.tags),
            example_sentence=card.example_sentence,
            phonetic=card.phonetic,
            audio_url=card.audio_url,
            created_at=card.created_at,
        )
