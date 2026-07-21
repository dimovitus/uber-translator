"""Unit tests for user commands helpers and presenters."""

from uuid import uuid4
from datetime import UTC, datetime

from delivery.commands import BOT_COMMANDS
from delivery.handlers.helpers import parse_word_input
from delivery.presenters.menu import MenuPresenter
from domain.entities import WordEntry


def test_help_text_lists_all_commands():
    text = MenuPresenter.help_text()
    for command in (
        "/start",
        "/help",
        "/add",
        "/delete",
        "/find",
        "/my",
        "/quiz",
        "/learn",
        "/game",
        "/review",
        "/stats",
        "/settings",
        "/ai",
        "/reminder",
    ):
        assert command in text


def test_bot_commands_registered():
    command_names = {item.command for item in BOT_COMMANDS}
    assert command_names >= {"start", "help", "add", "find", "my", "quiz", "review", "stats", "settings"}


def test_parse_word_input_with_dash():
    term, translation = parse_word_input("hello — привет")
    assert term == "hello"
    assert translation == "привет"


def test_parse_word_input_term_only():
    term, translation = parse_word_input("hello")
    assert term == "hello"
    assert translation is None


def test_words_list_empty():
    assert "пуст" in MenuPresenter.words_list([]).lower()


def test_words_list_shows_entries():
    now = datetime.now(UTC)
    words = [
        WordEntry(
            id=uuid4(),
            deck_id=uuid4(),
            deck_name="Default",
            term="cat",
            translation="кот",
            tags=[],
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    ]
    text = MenuPresenter.words_list(words)
    assert "cat" in text
    assert "кот" in text


def test_search_results_empty():
    text = MenuPresenter.search_results("xyz", [])
    assert "ничего не найдено" in text.lower()


def test_search_results_with_matches():
    now = datetime.now(UTC)
    words = [
        WordEntry(
            id=uuid4(),
            deck_id=uuid4(),
            deck_name="Travel",
            term="bus",
            translation="автобус",
            tags=[],
            example_sentence=None,
            phonetic=None,
            audio_url=None,
            created_at=now,
        ),
    ]
    text = MenuPresenter.search_results("bus", words)
    assert "bus" in text
    assert "Travel" in text
