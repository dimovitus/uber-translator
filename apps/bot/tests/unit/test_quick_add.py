"""Tests for quick-add message validation."""

from delivery.handlers.helpers import is_quick_add_text, parse_word_input
from shared.lang import orient_word_pair


def test_is_quick_add_text_accepts_single_word():
    assert is_quick_add_text("Absorb")
    assert is_quick_add_text("поглощать")
    assert is_quick_add_text("hello — привет")


def test_is_quick_add_text_rejects_commands_and_long_text():
    assert not is_quick_add_text("/start")
    assert not is_quick_add_text("")
    assert not is_quick_add_text("   ")
    assert not is_quick_add_text("a" * 81)
    assert not is_quick_add_text("line one\nline two")


def test_parse_word_input_manual_pair():
    term, translation = parse_word_input("hello — привет")
    assert term == "hello"
    assert translation == "привет"


def test_orient_word_pair_swaps_russian_input():
    term, translation = orient_word_pair(
        "поглощать",
        "absorb",
        native="ru",
        learning="en",
    )
    assert term == "absorb"
    assert translation == "поглощать"


def test_orient_word_pair_keeps_english_input():
    term, translation = orient_word_pair(
        "Conclusion",
        "Заключение",
        native="ru",
        learning="en",
    )
    assert term == "Conclusion"
    assert translation == "Заключение"
