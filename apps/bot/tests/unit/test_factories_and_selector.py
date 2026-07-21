"""Unit tests for domain factories and card selector."""

from uuid import uuid4

from domain.entities import CardState
from domain.factories import CardFactory, ReviewLogFactory, StudySessionFactory
from domain.services.card_selector import CardSelector
from domain.entities import CardProgress
from datetime import UTC, datetime, timedelta


def test_card_factory_creates_card():
    deck_id = uuid4()
    card = CardFactory.create(deck_id, "hello", "привет")
    assert card.deck_id == deck_id
    assert card.term == "hello"
    assert card.translation == "привет"


def test_study_session_factory_creates_session():
    user_id = uuid4()
    deck_id = uuid4()
    session = StudySessionFactory.create(user_id, deck_id)
    assert session.user_id == user_id
    assert session.deck_id == deck_id
    assert session.cards_reviewed == 0


def test_review_log_factory_creates_log():
    user_id = uuid4()
    card_id = uuid4()
    log = ReviewLogFactory.create(user_id, card_id, grade=2, response_time_ms=100)
    assert log.user_id == user_id
    assert log.card_id == card_id
    assert log.grade == 2


def test_card_selector_orders_by_due_date():
    now = datetime.now(UTC)
    first = CardProgress(
        id=uuid4(),
        user_id=uuid4(),
        card_id=uuid4(),
        state=CardState.REVIEW,
        stability=1.0,
        difficulty=0.0,
        interval_days=1,
        repetitions=1,
        lapses=0,
        due_at=now - timedelta(hours=2),
        last_reviewed_at=None,
    )
    second = CardProgress(
        id=uuid4(),
        user_id=uuid4(),
        card_id=uuid4(),
        state=CardState.REVIEW,
        stability=1.0,
        difficulty=0.0,
        interval_days=1,
        repetitions=1,
        lapses=0,
        due_at=now - timedelta(hours=1),
        last_reviewed_at=None,
    )

    selected = CardSelector().select_due([second, first], limit=1)
    assert selected == [first]
