"""Unit tests for menu presenter extensions."""

from uuid import uuid4
from datetime import UTC, datetime

from delivery.presenters.menu import MenuPresenter
from domain.entities import Deck, WordEntry
from domain.value_objects.dashboard import DashboardStatistics


def test_word_added_message():
    entry = WordEntry(
        id=uuid4(),
        deck_id=uuid4(),
        deck_name="Test",
        term="cat",
        translation="кот",
        tags=[],
        example_sentence=None,
        phonetic=None,
        audio_url=None,
        created_at=datetime.now(UTC),
    )
    text = MenuPresenter.word_added(entry)
    assert "cat" in text
    assert "кот" in text


def test_statistics_message():
    stats = DashboardStatistics(
        user_id=uuid4(),
        current_streak=3,
        longest_streak=5,
        total_xp=100,
        cards_learned=10,
        total_cards=12,
        due_cards=2,
        reviews_total=50,
        reviews_today=4,
        accuracy_7d=0.85,
        study_sessions_total=3,
        last_study_date=None,
    )
    text = MenuPresenter.statistics(stats)
    assert "Серия: 3" in text
    assert "85%" in text


def test_decks_list_empty():
    assert "нет колод" in MenuPresenter.decks_list([]).lower()


def test_decks_list_shows_counts():
    deck = Deck(
        id=uuid4(),
        user_id=uuid4(),
        name="Travel",
        source_lang="en",
        target_lang="ru",
        is_public=False,
        card_count=7,
        created_at=datetime.now(UTC),
    )
    text = MenuPresenter.decks_list([deck])
    assert "Travel" in text
    assert "7" in text
