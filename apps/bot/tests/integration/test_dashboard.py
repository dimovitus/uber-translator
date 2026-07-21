"""Integration tests for DashboardService."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from application.dashboard.service import DashboardService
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
from domain.value_objects.review import ReviewGrade
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
    DashboardRepository,
    DeckRepository,
    ReviewLogRepository,
    StudySessionRepository,
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)


@pytest.fixture
def dashboard_service(session_factory):
    return DashboardService(
        DashboardRepository(session_factory),
        UserStatsRepository(session_factory),
        CardProgressRepository(session_factory),
        UserSettingsRepository(session_factory),
    )


async def _seed_user(user_repo, settings_repo, stats_repo):
    user = await user_repo.create(888001, "dash_user", "Dash")
    await settings_repo.upsert(
        UserSettings(
            user_id=user.id,
            ui_language="ru",
            native_language="ru",
            learning_language="en",
            daily_new_limit=20,
            daily_review_limit=100,
            reminders_enabled=False,
            timezone="UTC",
            reminder_time="09:00",
        ),
    )
    await stats_repo.upsert(
        UserStats(
            user_id=user.id,
            current_streak=5,
            longest_streak=10,
            total_xp=250,
            cards_learned=3,
            last_study_date=datetime.now(UTC),
        ),
    )
    return user


@pytest.mark.asyncio
async def test_dashboard_statistics(session_factory, dashboard_service):
    user_repo = UserRepository(session_factory)
    settings_repo = UserSettingsRepository(session_factory)
    stats_repo = UserStatsRepository(session_factory)
    deck_repo = DeckRepository(session_factory)
    card_repo = CardRepository(session_factory)

    user = await _seed_user(user_repo, settings_repo, stats_repo)
    now = datetime.now(UTC)

    deck = await deck_repo.create(
        Deck(
            id=uuid4(),
            user_id=user.id,
            name="Dashboard",
            source_lang="en",
            target_lang="ru",
            is_public=False,
            card_count=0,
            created_at=now,
        ),
    )
    await card_repo.create(
        Card(
            id=uuid4(),
            deck_id=deck.id,
            term="run",
            translation="бежать",
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    )

    stats = await dashboard_service.statistics(user.id, now_utc=now)

    assert stats.current_streak == 5
    assert stats.total_xp == 250
    assert stats.total_cards == 1
    assert stats.reviews_today == 0


@pytest.mark.asyncio
async def test_dashboard_charts_and_errors(session_factory, dashboard_service):
    user_repo = UserRepository(session_factory)
    settings_repo = UserSettingsRepository(session_factory)
    stats_repo = UserStatsRepository(session_factory)
    deck_repo = DeckRepository(session_factory)
    card_repo = CardRepository(session_factory)
    progress_repo = CardProgressRepository(session_factory)
    review_log_repo = ReviewLogRepository(session_factory)
    study_session_repo = StudySessionRepository(session_factory)

    user = await _seed_user(user_repo, settings_repo, stats_repo)
    now = datetime.now(UTC)

    deck = await deck_repo.create(
        Deck(
            id=uuid4(),
            user_id=user.id,
            name="Errors",
            source_lang="en",
            target_lang="ru",
            is_public=False,
            card_count=0,
            created_at=now,
        ),
    )
    card_id = uuid4()
    await card_repo.create(
        Card(
            id=card_id,
            deck_id=deck.id,
            term="bear",
            translation="медведь",
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    )
    await progress_repo.upsert(
        CardProgress(
            id=uuid4(),
            user_id=user.id,
            card_id=card_id,
            state=CardState.RELEARNING,
            stability=1.0,
            difficulty=0.3,
            interval_days=1,
            repetitions=2,
            lapses=3,
            due_at=now,
            last_reviewed_at=now,
        ),
    )

    session = await study_session_repo.create(
        StudySession(
            id=uuid4(),
            user_id=user.id,
            deck_id=deck.id,
            cards_reviewed=2,
            cards_new=0,
            duration_sec=300,
            started_at=now,
        ),
    )

    for grade in (ReviewGrade.AGAIN, ReviewGrade.AGAIN, ReviewGrade.GOOD):
        await review_log_repo.insert(
            ReviewLog(
                id=uuid4(),
                user_id=user.id,
                card_id=card_id,
                session_id=session.id,
                grade=int(grade),
                response_time_ms=1200,
                stability_before=1.0,
                stability_after=0.5,
                reviewed_at=now - timedelta(hours=1),
            ),
        )

    charts = await dashboard_service.charts(user.id, days=7, now_utc=now)
    errors = await dashboard_service.errors(user.id, limit=5)
    retention = await dashboard_service.retention(user.id)
    streak = await dashboard_service.streak(user.id, days=7, now_utc=now)

    assert len(charts.activity) == 7
    assert charts.grade_distribution["again"] == 2
    assert charts.grade_distribution["good"] == 1
    assert len(charts.reviews_trend) == 7
    assert len(errors) == 1
    assert errors[0].term == "bear"
    assert errors[0].lapses == 3
    assert errors[0].error_rate == pytest.approx(2 / 3, rel=1e-3)
    assert retention.by_state["relearning"] == 1
    assert streak.current_streak == 5
    assert streak.calendar[-1].studied is True
