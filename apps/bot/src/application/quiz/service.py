"""Quiz engine application service."""

from uuid import UUID

from domain.entities import QuizResult, QuizSession, QuizTask, WordEntry
from domain.services.quiz_engine import QuizEngine
from domain.value_objects.quiz import QuizType


class QuizEngineService:
    """Generates quiz tasks from word lists and grades answers."""

    def __init__(self, engine: QuizEngine | None = None) -> None:
        self._engine = engine or QuizEngine()

    def create_quiz(
        self,
        words: list[WordEntry],
        types: list[QuizType] | None = None,
        *,
        count: int | None = None,
    ) -> QuizSession:
        return self._engine.generate_session(words, types, count=count)

    def grade_answer(self, task: QuizTask, user_answer: str) -> QuizResult:
        return self._engine.grade(task, user_answer)

    def grade_answers(
        self,
        tasks: list[QuizTask],
        answers: dict[UUID, str],
    ) -> list[QuizResult]:
        return self._engine.grade_session(tasks, answers)
