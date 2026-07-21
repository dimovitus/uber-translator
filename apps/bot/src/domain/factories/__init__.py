"""Domain factories — card, quiz, keyboard, session."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from domain.entities import Card, ReviewLog, StudySession


class CardFactory:
    @staticmethod
    def create(deck_id: UUID, term: str, translation: str) -> Card:
        now = datetime.now(UTC)
        return Card(
            id=uuid4(),
            deck_id=deck_id,
            term=term.strip(),
            translation=translation.strip(),
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
            tags=[],
        )


class StudySessionFactory:
    @staticmethod
    def create(user_id: UUID, deck_id: UUID) -> StudySession:
        now = datetime.now(UTC)
        return StudySession(
            id=uuid4(),
            user_id=user_id,
            deck_id=deck_id,
            cards_reviewed=0,
            cards_new=0,
            duration_sec=0,
            started_at=now,
        )


class ReviewLogFactory:
    @staticmethod
    def create(
        user_id: UUID,
        card_id: UUID,
        grade: int,
        response_time_ms: int,
        *,
        session_id: UUID | None = None,
        stability_before: float = 0.0,
        stability_after: float = 0.0,
    ) -> ReviewLog:
        return ReviewLog(
            id=uuid4(),
            user_id=user_id,
            card_id=card_id,
            session_id=session_id,
            grade=grade,
            response_time_ms=response_time_ms,
            stability_before=stability_before,
            stability_after=stability_after,
            reviewed_at=datetime.now(UTC),
        )
