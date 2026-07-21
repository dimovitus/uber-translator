"""Integration tests for SQLAlchemy repositories."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from domain.entities import (
    Card,
    CardProgress,
    CardState,
    Deck,
    ReviewLog,
    StudySession,
    UserSettings,
    UserStats,
)
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
    DeckRepository,
    ReviewLogRepository,
    StudySessionRepository,
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)


@pytest.fixture
def user_repo(session_factory):
    return UserRepository(session_factory)


@pytest.fixture
def settings_repo(session_factory):
    return UserSettingsRepository(session_factory)


@pytest.fixture
def stats_repo(session_factory):
    return UserStatsRepository(session_factory)


@pytest.fixture
def deck_repo(session_factory):
    return DeckRepository(session_factory)


@pytest.fixture
def card_repo(session_factory):
    return CardRepository(session_factory)


@pytest.fixture
def progress_repo(session_factory):
    return CardProgressRepository(session_factory)


@pytest.fixture
def review_log_repo(session_factory):
    return ReviewLogRepository(session_factory)


@pytest.fixture
def study_session_repo(session_factory):
    return StudySessionRepository(session_factory)


@pytest.mark.asyncio
async def test_user_repository(user_repo):
    created = await user_repo.create(123456, "alice", "Alice")
    assert created.telegram_id == 123456
    assert created.username == "alice"

    found = await user_repo.find_by_telegram_id(123456)
    assert found is not None
    assert found.id == created.id

    by_id = await user_repo.find_by_id(created.id)
    assert by_id is not None
    assert by_id.telegram_id == 123456

    await user_repo.update_last_active(created.id)
    updated = await user_repo.find_by_telegram_id(123456)
    assert updated is not None
    assert updated.last_active_at >= created.last_active_at


@pytest.mark.asyncio
async def test_user_settings_and_stats(user_repo, settings_repo, stats_repo):
    user = await user_repo.create(999, None, "Bob")

    settings = await settings_repo.upsert(
        UserSettings(
            user_id=user.id,
            ui_language="en",
            native_language="ru",
            learning_language="de",
            daily_new_limit=10,
            daily_review_limit=50,
            reminders_enabled=False,
            timezone="Europe/Moscow",
            reminder_time="09:00",
        ),
    )
    assert settings.learning_language == "de"

    stats = await stats_repo.upsert(
        UserStats(
            user_id=user.id,
            current_streak=3,
            longest_streak=5,
            total_xp=120,
            cards_learned=15,
            last_study_date=datetime.now(UTC),
        ),
    )
    assert stats.total_xp == 120

    found_settings = await settings_repo.find_by_user_id(user.id)
    found_stats = await stats_repo.find_by_user_id(user.id)
    assert found_settings is not None
    assert found_stats is not None


@pytest.mark.asyncio
async def test_deck_and_card_repositories(user_repo, deck_repo, card_repo):
    user = await user_repo.create(42, "learner", "Learner")
    deck_id = uuid4()
    now = datetime.now(UTC)

    deck = await deck_repo.create(
        Deck(
            id=deck_id,
            user_id=user.id,
            name="Travel",
            source_lang="en",
            target_lang="ru",
            is_public=False,
            card_count=0,
            created_at=now,
        ),
    )
    assert deck.name == "Travel"

    card = await card_repo.create(
        Card(
            id=uuid4(),
            deck_id=deck.id,
            term="hello",
            translation="привет",
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    )
    assert card.term == "hello"

    updated_deck = await deck_repo.find_by_id(deck.id)
    assert updated_deck is not None
    assert updated_deck.card_count == 1

    cards = await card_repo.find_by_deck_id(deck.id)
    assert len(cards) == 1

    await card_repo.delete(card.id)
    final_deck = await deck_repo.find_by_id(deck.id)
    assert final_deck is not None
    assert final_deck.card_count == 0


@pytest.mark.asyncio
async def test_card_progress_and_review_flow(
    user_repo,
    deck_repo,
    card_repo,
    progress_repo,
    review_log_repo,
    study_session_repo,
):
    user = await user_repo.create(777, None, "Student")
    now = datetime.now(UTC)
    deck = await deck_repo.create(
        Deck(
            id=uuid4(),
            user_id=user.id,
            name="Basics",
            source_lang="en",
            target_lang="ru",
            is_public=False,
            card_count=0,
            created_at=now,
        ),
    )
    card = await card_repo.create(
        Card(
            id=uuid4(),
            deck_id=deck.id,
            term="cat",
            translation="кот",
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    )

    progress = await progress_repo.upsert(
        CardProgress(
            id=uuid4(),
            user_id=user.id,
            card_id=card.id,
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
    due = await progress_repo.find_due_cards(user.id, limit=10)
    assert len(due) == 1
    assert due[0].id == progress.id

    session = await study_session_repo.create(
        StudySession(
            id=uuid4(),
            user_id=user.id,
            deck_id=deck.id,
            cards_reviewed=0,
            cards_new=1,
            duration_sec=0,
            started_at=now,
        ),
    )

    log = await review_log_repo.insert(
        ReviewLog(
            id=uuid4(),
            user_id=user.id,
            card_id=card.id,
            session_id=session.id,
            grade=2,
            response_time_ms=1500,
            stability_before=0.0,
            stability_after=1.5,
            reviewed_at=now,
        ),
    )
    logs = await review_log_repo.find_by_session(session.id)
    assert len(logs) == 1
    assert logs[0].id == log.id

    finished = await study_session_repo.finish(session.id, duration_sec=60)
    assert finished.finished_at is not None
    assert finished.duration_sec == 60
