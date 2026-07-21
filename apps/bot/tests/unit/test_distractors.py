"""Unit tests for quiz distractor generation."""

from datetime import UTC, datetime
from uuid import uuid4

from domain.entities import WordEntry
from domain.services.distractors import (
    build_russian_choice_options,
    pick_term_distractors,
    pick_translation_distractors,
)
from domain.services.quiz_generators import MultipleChoiceGenerator, ReverseChoiceGenerator
from shared.lang import is_cyrillic, is_latin


def _word(term: str, translation: str) -> WordEntry:
    now = datetime.now(UTC)
    return WordEntry(
        id=uuid4(),
        deck_id=uuid4(),
        deck_name="Test",
        term=term,
        translation=translation,
        tags=[],
        example_sentence=None,
        phonetic=None,
        audio_url=None,
        created_at=now,
    )


def test_term_distractors_do_not_use_numbered_fallback():
    word = _word("Absorb", "поглощать")
    distractors = pick_term_distractors(word, [word], count=3)

    assert len(distractors) == 3
    assert all("(" not in item for item in distractors)
    assert all(item.casefold() != "absorb" for item in distractors)


def test_translation_distractors_use_russian_fallback():
    word = _word("hello", "привет")
    distractors = pick_translation_distractors(word, [word], count=3)

    assert len(distractors) == 3
    assert all("(" not in item for item in distractors)
    assert all(item.casefold() != "привет" for item in distractors)


def test_reverse_choice_options_are_unique():
    word = _word("Absorb", "поглощать")
    task = ReverseChoiceGenerator().generate(word, [word])

    assert len(task.options) == 4
    assert len({option.casefold() for option in task.options}) == 4
    assert word.translation in task.options
    assert task.prompt == "Absorb"
    assert all(is_cyrillic(option) for option in task.options)
    assert all(not is_latin(option) for option in task.options)


def test_multiple_choice_never_includes_english_term():
    word = _word("Absorb", "поглощать")
    task = MultipleChoiceGenerator().generate(word, [word])

    assert word.term not in task.options
    assert word.term.casefold() not in {option.casefold() for option in task.options}
    assert all(is_cyrillic(option) for option in task.options)


def test_invalid_translation_pair_is_excluded_from_options():
    invalid = _word("Absorb", "Absorb")
    options = build_russian_choice_options(invalid, [invalid], count=4)

    assert "Absorb" not in options
    assert all(is_cyrillic(option) for option in options)
