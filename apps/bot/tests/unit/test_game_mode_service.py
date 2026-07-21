"""Unit tests for GameModeService."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from application.game.service import GameModeService, MAX_GAME_TASKS
from domain.entities import WordEntry
from domain.errors import EmptyWordListError
from domain.value_objects.quiz import QuizType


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


def test_empty_word_list_raises():
    service = GameModeService()
    with pytest.raises(EmptyWordListError):
        service.create_session([])


def test_game_session_one_task_per_word():
    service = GameModeService()
    words = [_word("hello", "привет"), _word("cat", "кот")]
    session = service.create_session(words)

    assert session.word_count == 2
    assert len(session.tasks) == 2
    assert len({task.word_id for task in session.tasks}) == 2


def test_game_session_single_word_has_one_task():
    service = GameModeService()
    words = [_word("hello", "привет")]
    session = service.create_session(words)

    assert session.word_count == 1
    assert len(session.tasks) == 1


def test_game_session_caps_task_count():
    service = GameModeService()
    words = [_word(f"word{index}", f"перевод{index}") for index in range(40)]
    session = service.create_session(words, max_tasks=MAX_GAME_TASKS)

    assert len(session.tasks) == MAX_GAME_TASKS
    assert len({task.word_id for task in session.tasks}) == MAX_GAME_TASKS


def test_game_session_skips_invalid_translation_pairs():
    service = GameModeService()
    words = [_word("Absorb", "Absorb"), _word("hello", "привет")]
    session = service.create_session(words)

    assert session.word_count == 1
    assert all(task.word_id == words[1].id for task in session.tasks)
