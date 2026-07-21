"""Unit tests for QuizEngine."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from domain.entities import WordEntry
from domain.errors import EmptyWordListError
from domain.services.quiz_engine import QuizEngine
from domain.value_objects.quiz import QuizType


def _word(
    term: str,
    translation: str,
    *,
    example: str | None = None,
    audio_url: str | None = None,
) -> WordEntry:
    now = datetime.now(UTC)
    return WordEntry(
        id=uuid4(),
        deck_id=uuid4(),
        deck_name="Test",
        term=term,
        translation=translation,
        tags=[],
        example_sentence=example,
        phonetic=None,
        audio_url=audio_url,
        created_at=now,
    )


@pytest.fixture
def words():
    return [
        _word("hello", "привет"),
        _word("world", "мир"),
        _word("cat", "кот", example="The cat is sleeping."),
        _word("dog", "собака", audio_url="https://example.com/dog.mp3"),
    ]


def test_empty_word_list_raises():
    engine = QuizEngine()
    with pytest.raises(EmptyWordListError):
        engine.generate_session([])


def test_generates_all_quiz_types(words):
    engine = QuizEngine()
    session = engine.generate_session(words, QuizType.all())

    assert session.word_count == len(words)
    assert len(session.tasks) == len(words)
    generated_types = {task.type for task in session.tasks}
    assert QuizType.MULTIPLE_CHOICE.value in generated_types
    assert QuizType.TYPING.value in generated_types


def test_multiple_choice_has_options(words):
    engine = QuizEngine()
    session = engine.generate_session(words[:3], [QuizType.MULTIPLE_CHOICE], count=1)
    task = session.tasks[0]

    assert task.type == QuizType.MULTIPLE_CHOICE.value
    assert len(task.options) == 4
    assert task.correct_answer in task.options
    assert all(option != task.prompt for option in task.options)


def test_invalid_word_pair_is_skipped():
    engine = QuizEngine()
    invalid = [_word("Absorb", "Absorb")]
    with pytest.raises(EmptyWordListError):
        engine.generate_session(invalid, [QuizType.MULTIPLE_CHOICE], count=1)


def test_mixed_word_list_uses_only_valid_pairs():
    engine = QuizEngine()
    mixed = [_word("Absorb", "Absorb"), _word("hello", "привет")]
    session = engine.generate_session(mixed, [QuizType.MULTIPLE_CHOICE], count=2)

    assert len(session.tasks) == 1
    assert session.tasks[0].word_id == mixed[1].id
    assert "Absorb" not in session.tasks[0].options


def test_typing_task(words):
    engine = QuizEngine()
    session = engine.generate_session(words, [QuizType.TYPING], count=1)
    task = session.tasks[0]
    source = next(word for word in words if word.id == task.word_id)

    assert task.type == QuizType.TYPING.value
    assert task.prompt == source.term
    assert task.correct_answer == source.translation
    assert task.options == []


def test_reverse_translation_task(words):
    engine = QuizEngine()
    session = engine.generate_session(words, [QuizType.REVERSE], count=1)
    task = session.tasks[0]
    source = next(word for word in words if word.id == task.word_id)

    assert task.prompt == source.term
    assert task.correct_answer == source.translation


def test_reverse_choice_task(words):
    engine = QuizEngine()
    session = engine.generate_session(words[:3], [QuizType.REVERSE_CHOICE], count=1)
    task = session.tasks[0]
    source = next(word for word in words if word.id == task.word_id)

    assert task.type == QuizType.REVERSE_CHOICE.value
    assert task.prompt == source.term
    assert task.correct_answer == source.translation
    assert len(task.options) == 4
    assert source.translation in task.options


def test_true_false_task(words):
    engine = QuizEngine()
    session = engine.generate_session(words[:1], [QuizType.TRUE_FALSE], count=1)
    task = session.tasks[0]

    assert task.type == QuizType.TRUE_FALSE.value
    assert len(task.options) == 2
    assert task.correct_answer in task.options


def test_audio_task(words):
    engine = QuizEngine()
    session = engine.generate_session(words, [QuizType.AUDIO], count=4)
    audio_task = next(task for task in session.tasks if task.word_id == words[3].id)

    assert audio_task.audio_url == "https://example.com/dog.mp3"


def test_context_task_uses_example_sentence(words):
    engine = QuizEngine()
    session = engine.generate_session(words, [QuizType.CONTEXT], count=4)
    context_task = next(task for task in session.tasks if task.word_id == words[2].id)

    assert "______" in context_task.prompt
    assert "cat" not in context_task.prompt.lower() or "______" in context_task.prompt
    assert context_task.correct_answer == "кот"


def test_context_task_fallback_has_blank(words):
    engine = QuizEngine()
    session = engine.generate_session(words[:1], [QuizType.CONTEXT], count=1)
    task = session.tasks[0]

    assert "______" in task.prompt
    assert "hello" in task.prompt
    assert "→" in task.prompt
    assert task.correct_answer == "привет"


def test_grade_answer(words):
    engine = QuizEngine()
    session = engine.generate_session(words[:1], [QuizType.TYPING], count=1)
    task = session.tasks[0]

    correct = engine.grade(task, task.correct_answer)
    wrong = engine.grade(task, "wrong")

    assert correct.is_correct is True
    assert wrong.is_correct is False
