"""Deck repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from domain.entities import Deck
from infrastructure.persistence.mappers import to_deck
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import DeckModel


class DeckRepository(BaseRepository):
    async def find_by_user_id(self, user_id: UUID) -> list[Deck]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(DeckModel)
                .where(DeckModel.user_id == str(user_id))
                .order_by(DeckModel.created_at.desc()),
            )
            return [to_deck(model) for model in result.scalars().all()]

    async def find_by_id(self, deck_id: UUID) -> Deck | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(DeckModel).where(DeckModel.id == str(deck_id)),
            )
            model = result.scalar_one_or_none()
            return to_deck(model) if model else None

    async def find_by_name(self, user_id: UUID, name: str) -> Deck | None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(DeckModel).where(
                    DeckModel.user_id == str(user_id),
                    DeckModel.name == name,
                ),
            )
            model = result.scalar_one_or_none()
            return to_deck(model) if model else None

    async def create(self, deck: Deck) -> Deck:
        model = DeckModel(
            id=str(deck.id),
            user_id=str(deck.user_id),
            name=deck.name,
            source_lang=deck.source_lang,
            target_lang=deck.target_lang,
            is_public=deck.is_public,
            card_count=deck.card_count,
            created_at=deck.created_at,
        )

        async with self._session_factory() as session:
            session.add(model)
            try:
                await session.commit()
            except IntegrityError:
                await session.rollback()
                raise
            await session.refresh(model)
            return to_deck(model)

    async def delete(self, deck_id: UUID) -> None:
        async with self._session_factory() as session:
            result = await session.execute(
                select(DeckModel).where(DeckModel.id == str(deck_id)),
            )
            model = result.scalar_one_or_none()
            if model is None:
                return
            await session.delete(model)
            await session.commit()
