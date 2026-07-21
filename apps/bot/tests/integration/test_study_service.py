"""Integration tests for StudyService and GamificationService."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from application.deck.service import DeckService
from application.gamification.service import GamificationService
from application.learning.service import LearningProgressService
from application.review.service import ReviewEngineService
from application.study.service import StudyService
from application.user.service import UserService
from domain.entities import Card, CardProgress, CardState
from domain.errors import EmptyDueCardsError
from domain.services.review_engine import ReviewEngine
from domain.value_objects.review import ReviewGrade
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
    DeckRepository,
    StudySessionRepository,
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)


@pytest.fixture
async def study_context(session_factory):
    user_service = UserService(
        UserRepository(session_factory),
        UserSettingsRepository(session_factory),
        UserStatsRepository(session_factory),
    )
    user, _ = await user_service.get_or_create(901, "study_user", "Study")

    deck_service = DeckService(DeckRepository(session_factory), UserSettingsRepository(session_factory))
    deck = await deck_service.get_or_create_default_deck(user.id)

    card_repo = CardRepository(session_factory)
    progress_repo = CardProgressRepository(session_factory)
    now = datetime.now(UTC)
    card_id = uuid4()

    await card_repo.create_with_progress(
        Card(
            id=card_id,
            deck_id=deck.id,
            term="study-term",
            translation="перевод",
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
        CardProgress(
            id=uuid4(),
            user_id=user.id,
            card_id=card_id,
            state=CardState.NEW,
            stability=0.0,
            difficulty=0.0,
            interval_days=0,
            repetitions=0,
            lapses=0,
            due_at=now - timedelta(minutes=1),
            last_reviewed_at=None,
        ),
    )

    review_service = ReviewEngineService(
        progress_repo,
        card_repo,
        ReviewEngine(),
    )
    gamification = GamificationService(UserStatsRepository(session_factory), UserSettingsRepository(session_factory))
    learning_progress = LearningProgressService(progress_repo, gamification)
    study_service = StudyService(
        progress_repo,
        StudySessionRepository(session_factory),
        card_repo,
        UserSettingsRepository(session_factory),
        deck_service,
        review_service,
        gamification,
        learning_progress,
    )
    return study_service, user, deck


@pytest.mark.asyncio
async def test_start_session_returns_due_cards(study_context):
    study_service, user, deck = study_context
    start = await study_service.start_session(user.id, deck.id)
    assert start.session.user_id == user.id
    assert len(start.cards) >= 1


@pytest.mark.asyncio
async def test_review_and_finish_session_updates_stats(study_context):
    study_service, user, deck = study_context
    start = await study_service.start_session(user.id, deck.id)
    card = start.cards[0]

    result = await study_service.review_card(
        user.id,
        start.session.id,
        card.id,
        ReviewGrade.GOOD,
        response_time_ms=500,
    )
    assert result.schedule.interval_days == 1

    finished = await study_service.finish_session(start.session.id, user.id)
    assert finished.cards_reviewed == 1
    assert finished.finished_at is not None


@pytest.mark.asyncio
async def test_start_session_without_due_cards_raises(session_factory):
    user_service = UserService(
        UserRepository(session_factory),
        UserSettingsRepository(session_factory),
        UserStatsRepository(session_factory),
    )
    user, _ = await user_service.get_or_create(902, "empty", "Empty")
    deck_service = DeckService(DeckRepository(session_factory), UserSettingsRepository(session_factory))
    deck = await deck_service.get_or_create_default_deck(user.id)

    gamification = GamificationService(UserStatsRepository(session_factory), UserSettingsRepository(session_factory))
    progress_repo = CardProgressRepository(session_factory)
    study_service = StudyService(
        progress_repo,
        StudySessionRepository(session_factory),
        CardRepository(session_factory),
        UserSettingsRepository(session_factory),
        deck_service,
        ReviewEngineService(
            progress_repo,
            CardRepository(session_factory),
            ReviewEngine(),
        ),
        gamification,
        LearningProgressService(progress_repo, gamification),
    )

    with pytest.raises(EmptyDueCardsError):
        await study_service.start_session(user.id, deck.id)
