"""Integration-style tests for QuizEngineService with dictionary words."""

import pytest

from application.quiz.service import QuizEngineService
from domain.services.quiz_engine import QuizEngine
from domain.value_objects.quiz import QuizType


@pytest.fixture
def quiz_service():
    return QuizEngineService(QuizEngine())


@pytest.mark.asyncio
async def test_create_quiz_from_dictionary_words(dictionary_service, quiz_service):
    dictionary, user = dictionary_service

    await dictionary.add_word(user.id, "sun", translation="солнце")
    await dictionary.add_word(user.id, "moon", translation="луна")
    await dictionary.add_word(user.id, "star", translation="звезда")

    words = await dictionary.list_words(user.id)
    session = quiz_service.create_quiz(
        words,
        [QuizType.MULTIPLE_CHOICE, QuizType.TYPING],
        count=3,
    )

    assert len(session.tasks) == 3
    assert session.tasks[0].type in {
        QuizType.MULTIPLE_CHOICE.value,
        QuizType.TYPING.value,
    }


@pytest.mark.asyncio
async def test_grade_quiz_session(dictionary_service, quiz_service):
    dictionary, user = dictionary_service
    entry = await dictionary.add_word(user.id, "book", translation="книга")
    words = await dictionary.list_words(user.id)

    session = quiz_service.create_quiz(words, [QuizType.TYPING], count=1)
    task = session.tasks[0]

    result = quiz_service.grade_answer(task, "книга")
    assert result.is_correct is True
    assert result.word_id == entry.id
