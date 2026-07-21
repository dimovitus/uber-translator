"""Card repository."""

from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from domain.entities import Card, CardProgress
from infrastructure.persistence.mappers import to_card
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import (
    CardModel,
    CardProgressModel,
    DeckModel,
    TagModel,
    card_tags,
)


class CardRepository(BaseRepository):
    @staticmethod
    def _normalize_term(term: str) -> str:
        return term.strip().lower()

    def _load_card_with_tags(self, model: CardModel) -> Card:
        tag_names = sorted(tag.name for tag in model.tags)
        return to_card(model, tags=tag_names)

    async def find_by_deck_id(self, deck_id: UUID) -> list[Card]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel)
                .options(selectinload(CardModel.tags))
                .where(CardModel.deck_id == str(deck_id))
                .order_by(CardModel.created_at.asc()),
            )
            return [self._load_card_with_tags(model) for model in result.scalars().all()]

    async def find_by_id(self, card_id: UUID) -> Card | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel)
                .options(selectinload(CardModel.tags))
                .where(CardModel.id == str(card_id)),
            )
            model = result.scalar_one_or_none()
            return self._load_card_with_tags(model) if model else None

    async def find_by_id_for_user(self, user_id: UUID, card_id: UUID) -> Card | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel)
                .options(selectinload(CardModel.tags))
                .join(DeckModel, CardModel.deck_id == DeckModel.id)
                .where(
                    CardModel.id == str(card_id),
                    DeckModel.user_id == str(user_id),
                ),
            )
            model = result.scalar_one_or_none()
            return self._load_card_with_tags(model) if model else None

    async def find_by_term_in_deck(self, deck_id: UUID, term: str) -> Card | None:
        normalized = self._normalize_term(term)
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel)
                .options(selectinload(CardModel.tags))
                .where(
                    CardModel.deck_id == str(deck_id),
                    CardModel.term_normalized == normalized,
                ),
            )
            model = result.scalar_one_or_none()
            return self._load_card_with_tags(model) if model else None

    def _base_user_query(self, user_id: UUID, *, deck_id: UUID | None = None):
        query = (
            select(CardModel)
            .options(selectinload(CardModel.tags))
            .join(DeckModel, CardModel.deck_id == DeckModel.id)
            .where(DeckModel.user_id == str(user_id))
        )
        if deck_id is not None:
            query = query.where(CardModel.deck_id == str(deck_id))
        return query

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        deck_id: UUID | None = None,
        tag: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Card]:
        query = self._base_user_query(user_id, deck_id=deck_id)

        if tag:
            normalized = tag.strip().lower()
            query = (
                query.join(card_tags, CardModel.id == card_tags.c.card_id)
                .join(TagModel, TagModel.id == card_tags.c.tag_id)
                .where(TagModel.name == normalized)
            )

        query = query.order_by(CardModel.created_at.desc()).limit(limit).offset(offset)

        async with self._session_factory() as session:
            result = await session.execute(query)
            return [self._load_card_with_tags(model) for model in result.scalars().all()]

    async def search(
        self,
        user_id: UUID,
        query: str,
        *,
        deck_id: UUID | None = None,
        limit: int = 50,
    ) -> list[Card]:
        pattern = f"%{query.strip().lower()}%"
        stmt = self._base_user_query(user_id, deck_id=deck_id).where(
            or_(
                func.lower(CardModel.term).like(pattern),
                func.lower(CardModel.translation).like(pattern),
            ),
        )
        stmt = stmt.order_by(CardModel.created_at.desc()).limit(limit)

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            return [self._load_card_with_tags(model) for model in result.scalars().all()]

    async def create(self, card: Card) -> Card:
        term_normalized = self._normalize_term(card.term)
        model = CardModel(
            id=str(card.id),
            deck_id=str(card.deck_id),
            term=card.term.strip(),
            term_normalized=term_normalized,
            translation=card.translation.strip(),
            example_sentence=card.example_sentence,
            phonetic=card.phonetic,
            audio_url=card.audio_url,
            created_at=card.created_at,
        )

        async with self._session_factory() as session:
            session.add(model)
            await session.execute(
                update(DeckModel)
                .where(DeckModel.id == str(card.deck_id))
                .values(card_count=DeckModel.card_count + 1),
            )
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                raise
            await session.refresh(model)
            return to_card(model, tags=[])

    async def create_with_progress(self, card: Card, progress: CardProgress) -> Card:
        term_normalized = self._normalize_term(card.term)
        card_model = CardModel(
            id=str(card.id),
            deck_id=str(card.deck_id),
            term=card.term.strip(),
            term_normalized=term_normalized,
            translation=card.translation.strip(),
            example_sentence=card.example_sentence,
            phonetic=card.phonetic,
            audio_url=card.audio_url,
            created_at=card.created_at,
        )
        progress_model = CardProgressModel(
            id=str(progress.id),
            user_id=str(progress.user_id),
            card_id=str(progress.card_id),
            state=progress.state.value,
            stability=progress.stability,
            difficulty=progress.difficulty,
            interval_days=progress.interval_days,
            repetitions=progress.repetitions,
            lapses=progress.lapses,
            due_at=progress.due_at,
            last_reviewed_at=progress.last_reviewed_at,
            correct_answers=progress.correct_answers,
            learned_at=progress.learned_at,
        )

        async with self._session_factory() as session:
            session.add(card_model)
            session.add(progress_model)
            await session.execute(
                update(DeckModel)
                .where(DeckModel.id == str(card.deck_id))
                .values(card_count=DeckModel.card_count + 1),
            )
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                raise
            await session.refresh(card_model)
            return to_card(card_model, tags=[])

    async def delete(self, card_id: UUID) -> None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel).where(CardModel.id == str(card_id)),
            )
            model = result.scalar_one_or_none()
            if model is None:
                return

            deck_id = model.deck_id
            await session.delete(model)
            await session.execute(
                update(DeckModel)
                .where(DeckModel.id == deck_id)
                .values(card_count=DeckModel.card_count - 1),
            )
            await session.commit()

    async def delete_for_user(self, user_id: UUID, card_id: UUID) -> bool:
        async with self._session_factory() as session:
            result = await session.execute(
                select(CardModel)
                .join(DeckModel, CardModel.deck_id == DeckModel.id)
                .where(
                    CardModel.id == str(card_id),
                    DeckModel.user_id == str(user_id),
                ),
            )
            model = result.scalar_one_or_none()
            if model is None:
                return False

            deck_id = model.deck_id
            await session.delete(model)
            await session.execute(
                update(DeckModel)
                .where(DeckModel.id == deck_id)
                .values(card_count=DeckModel.card_count - 1),
            )
            await session.commit()
            return True
