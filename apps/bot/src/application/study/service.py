"""Study session use cases."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from application.deck.service import DeckService
from application.gamification.service import GamificationService
from application.learning.service import LearningProgressService
from application.review.service import ReviewEngineService
from domain.entities import Card, CardProgress, CardState, ReviewSchedule, StudySession
from domain.errors import EmptyDueCardsError, StudySessionNotFoundError
from domain.factories import StudySessionFactory
from domain.services.learning_progress import LearningProgressResult
from domain.ports import (
    ICardProgressRepository,
    ICardRepository,
    IStudySessionRepository,
    IUserSettingsRepository,
)
from domain.services.card_selector import CardSelector
from shared.defaults import DEFAULT_DAILY_REVIEW_LIMIT


@dataclass
class StudySessionStart:
    session: StudySession
    cards: list[Card]


@dataclass
class ReviewCardResult:
    schedule: ReviewSchedule
    learning: LearningProgressResult


class StudyService:
    def __init__(
        self,
        progress_repo: ICardProgressRepository,
        session_repo: IStudySessionRepository,
        card_repo: ICardRepository,
        settings_repo: IUserSettingsRepository,
        deck_service: DeckService,
        review_service: ReviewEngineService,
        gamification_service: GamificationService,
        learning_progress_service: LearningProgressService,
        card_selector: CardSelector | None = None,
    ) -> None:
        self._progress_repo = progress_repo
        self._session_repo = session_repo
        self._card_repo = card_repo
        self._settings_repo = settings_repo
        self._deck_service = deck_service
        self._review_service = review_service
        self._gamification_service = gamification_service
        self._learning_progress_service = learning_progress_service
        self._card_selector = card_selector or CardSelector()

    async def start_session(
        self,
        user_id: UUID,
        deck_id: UUID | None = None,
        *,
        limit: int | None = None,
    ) -> StudySessionStart:
        deck = (
            await self._deck_service.get_deck(user_id, deck_id)
            if deck_id is not None
            else await self._deck_service.get_or_create_default_deck(user_id)
        )

        settings = await self._settings_repo.find_by_user_id(user_id)
        review_limit = limit or (settings.daily_review_limit if settings else DEFAULT_DAILY_REVIEW_LIMIT)

        due_progress = await self._progress_repo.find_due_cards(user_id, limit=review_limit * 2)
        deck_due = await self._filter_progress_for_deck(due_progress, deck.id)
        selected = self._card_selector.select_due(deck_due, review_limit)
        if not selected:
            raise EmptyDueCardsError("No due cards in this deck")

        cards = await self._load_cards(selected)
        session = StudySessionFactory.create(user_id, deck.id)
        created = await self._session_repo.create(session)
        return StudySessionStart(session=created, cards=cards)

    async def review_card(
        self,
        user_id: UUID,
        session_id: UUID,
        card_id: UUID,
        grade: int,
        response_time_ms: int,
    ) -> ReviewCardResult:
        session = await self._session_repo.find_by_id(session_id)
        if session is None or session.user_id != user_id:
            raise StudySessionNotFoundError(f"Study session not found: {session_id}")

        progress = await self._progress_repo.find_by_user_and_card(user_id, card_id)
        is_new = progress is not None and progress.state == CardState.NEW

        schedule = await self._review_service.review_word(
            user_id,
            card_id,
            grade,
            session_id=session_id,
            response_time_ms=response_time_ms,
        )
        learning = await self._learning_progress_service.record_from_grade(user_id, card_id, grade)
        await self._session_repo.record_review(session_id, is_new=is_new)
        await self._gamification_service.award_xp(user_id, 0, grade=grade)
        return ReviewCardResult(schedule=schedule, learning=learning)

    async def finish_session(self, session_id: UUID, user_id: UUID) -> StudySession:
        session = await self._session_repo.find_by_id(session_id)
        if session is None or session.user_id != user_id:
            raise StudySessionNotFoundError(f"Study session not found: {session_id}")

        duration_sec = max(0, int((datetime.now(UTC) - session.started_at).total_seconds()))
        return await self._session_repo.finish(session_id, duration_sec=duration_sec)

    async def _filter_progress_for_deck(
        self,
        progress_items: list[CardProgress],
        deck_id: UUID,
    ) -> list[CardProgress]:
        if not progress_items:
            return []

        deck_cards: list[CardProgress] = []
        for progress in progress_items:
            card = await self._card_repo.find_by_id(progress.card_id)
            if card is not None and card.deck_id == deck_id:
                deck_cards.append(progress)
        return deck_cards

    async def _load_cards(self, progress_items: list[CardProgress]) -> list[Card]:
        cards: list[Card] = []
        for progress in progress_items:
            card = await self._card_repo.find_by_id(progress.card_id)
            if card is not None:
                cards.append(card)
        return cards
