"""Tag repository."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from domain.entities import Tag
from infrastructure.persistence.mappers import to_tag
from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import CardModel, DeckModel, TagModel, card_tags


class TagRepository(BaseRepository):
    @staticmethod
    def normalize_name(name: str) -> str:
        return name.strip().lower()

    async def find_by_user_id(self, user_id: UUID) -> list[Tag]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(TagModel)
                .where(TagModel.user_id == str(user_id))
                .order_by(TagModel.name.asc()),
            )
            return [to_tag(model) for model in result.scalars().all()]

    async def find_or_create(self, user_id: UUID, name: str) -> Tag:
        normalized = self.normalize_name(name)
        if not normalized:
            raise ValueError("Tag name cannot be empty")

        async with self._session_factory() as session:
            result = await session.execute(
                select(TagModel).where(
                    TagModel.user_id == str(user_id),
                    TagModel.name == normalized,
                ),
            )
            model = result.scalar_one_or_none()
            if model is None:
                model = TagModel(
                    id=str(uuid4()),
                    user_id=str(user_id),
                    name=normalized,
                    created_at=datetime.now(UTC),
                )
                session.add(model)
                try:
                    await session.commit()
                    await session.refresh(model)
                except IntegrityError:
                    await session.rollback()
                    result = await session.execute(
                        select(TagModel).where(
                            TagModel.user_id == str(user_id),
                            TagModel.name == normalized,
                        ),
                    )
                    model = result.scalar_one()
            return to_tag(model)

    async def get_tags_for_card(self, card_id: UUID) -> list[Tag]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(TagModel)
                .join(card_tags, TagModel.id == card_tags.c.tag_id)
                .where(card_tags.c.card_id == str(card_id))
                .order_by(TagModel.name.asc()),
            )
            return [to_tag(model) for model in result.scalars().all()]

    async def add_tags_to_card(self, user_id: UUID, card_id: UUID, tag_ids: list[UUID]) -> None:
        if not tag_ids:
            return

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
            card = result.scalar_one_or_none()
            if card is None:
                return

            tag_id_strs = [str(tag_id) for tag_id in tag_ids]
            tags_result = await session.execute(
                select(TagModel).where(
                    TagModel.id.in_(tag_id_strs),
                    TagModel.user_id == str(user_id),
                ),
            )
            owned_tags = list(tags_result.scalars().all())
            if not owned_tags:
                return

            existing_ids = {tag.id for tag in card.tags}
            for tag in owned_tags:
                if tag.id not in existing_ids:
                    card.tags.append(tag)

            await session.commit()

    async def remove_tags_from_card(
        self,
        user_id: UUID,
        card_id: UUID,
        tag_names: list[str],
    ) -> None:
        normalized = [self.normalize_name(name) for name in tag_names if name.strip()]
        if not normalized:
            return

        async with self._session_factory() as session:
            card_result = await session.execute(
                select(CardModel.id)
                .join(DeckModel, CardModel.deck_id == DeckModel.id)
                .where(
                    CardModel.id == str(card_id),
                    DeckModel.user_id == str(user_id),
                ),
            )
            if card_result.scalar_one_or_none() is None:
                return

            await session.execute(
                delete(card_tags).where(
                    card_tags.c.card_id == str(card_id),
                    card_tags.c.tag_id.in_(
                        select(TagModel.id).where(
                            TagModel.user_id == str(user_id),
                            TagModel.name.in_(normalized),
                        ),
                    ),
                ),
            )
            await session.commit()

    async def set_card_tags(self, user_id: UUID, card_id: UUID, tag_ids: list[UUID]) -> None:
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
            card = result.scalar_one_or_none()
            if card is None:
                return

            await session.execute(
                delete(card_tags).where(card_tags.c.card_id == str(card_id)),
            )

            if tag_ids:
                tag_id_strs = [str(tag_id) for tag_id in tag_ids]
                tags_result = await session.execute(
                    select(TagModel).where(
                        TagModel.id.in_(tag_id_strs),
                        TagModel.user_id == str(user_id),
                    ),
                )
                card.tags = list(tags_result.scalars().all())

            await session.commit()
