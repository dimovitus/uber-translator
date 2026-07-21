"""Unit tests for deck presenter."""

from datetime import UTC, datetime
from uuid import uuid4

from delivery.presenters.deck import DeckPresenter
from domain.entities import Deck, WordEntry


def _deck(*, count: int = 3) -> Deck:
    return Deck(
        id=uuid4(),
        user_id=uuid4(),
        name="Мой словарь",
        source_lang="ru",
        target_lang="en",
        is_public=False,
        card_count=count,
        created_at=datetime.now(UTC),
    )


def _word(term: str, translation: str) -> WordEntry:
    now = datetime.now(UTC)
    return WordEntry(
        id=uuid4(),
        deck_id=uuid4(),
        deck_name="Мой словарь",
        term=term,
        translation=translation,
        tags=[],
        example_sentence=None,
        phonetic=None,
        audio_url=None,
        created_at=now,
    )


def test_words_page_shows_numbered_entries():
    deck = _deck(count=2)
    words = [_word("hello", "привет"), _word("cat", "кот")]

    text = DeckPresenter.words_page(deck, words, page=0, total=2)

    assert "1. hello — привет" in text
    assert "2. cat — кот" in text
    assert "Страница 1/1" in text


def test_words_page_empty_deck():
    deck = _deck(count=0)

    text = DeckPresenter.words_page(deck, [], page=0, total=0)

    assert "Колода пуста" in text


def test_words_page_pagination_header():
    deck = _deck(count=25)
    words = [_word(f"word{index}", f"перевод{index}") for index in range(10)]

    text = DeckPresenter.words_page(deck, words, page=1, total=25, page_size=10)

    assert "Страница 2/3" in text
    assert "25 слов" in text
