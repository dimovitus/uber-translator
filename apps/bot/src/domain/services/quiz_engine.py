"""Quiz engine — generates tasks from a word list."""

import random
from uuid import UUID, uuid4

from domain.entities import QuizResult, QuizSession, QuizTask, WordEntry
from domain.errors import EmptyWordListError, QuizError, UnknownQuizTypeError
from domain.services.distractors import normalize
from domain.services.quiz_generators import GENERATORS
from domain.value_objects.quiz import QuizType
from shared.lang import filter_valid_word_entries


class QuizEngine:
    """Pure quiz generation and grading."""

    def generate_session(
        self,
        words: list[WordEntry],
        types: list[QuizType] | None = None,
        *,
        count: int | None = None,
    ) -> QuizSession:
        if not words:
            raise EmptyWordListError("Word list is empty")

        valid_words = filter_valid_word_entries(words)
        if not valid_words:
            raise EmptyWordListError("No words with valid ru/en translations")

        selected_types = types or QuizType.all()
        self._validate_types(selected_types)

        selected_words = self._select_words(valid_words, count)
        tasks = self._build_tasks(selected_words, valid_words, selected_types)

        if not tasks:
            raise EmptyWordListError("No quiz tasks generated")

        return QuizSession(
            id=uuid4(),
            tasks=tasks,
            word_count=len(selected_words),
            types=[quiz_type.value for quiz_type in selected_types],
        )

    def grade(self, task: QuizTask, user_answer: str) -> QuizResult:
        is_correct = normalize(user_answer) == normalize(task.correct_answer)
        return QuizResult(
            task_id=task.id,
            word_id=task.word_id,
            is_correct=is_correct,
            correct_answer=task.correct_answer,
            user_answer=user_answer.strip(),
        )

    def grade_session(self, tasks: list[QuizTask], answers: dict[UUID, str]) -> list[QuizResult]:
        results: list[QuizResult] = []
        for task in tasks:
            user_answer = answers.get(task.id, "")
            results.append(self.grade(task, user_answer))
        return results

    @staticmethod
    def _validate_types(types: list[QuizType]) -> None:
        for quiz_type in types:
            if quiz_type not in GENERATORS:
                raise UnknownQuizTypeError(f"Unsupported quiz type: {quiz_type}")

    @staticmethod
    def _select_words(words: list[WordEntry], count: int | None) -> list[WordEntry]:
        shuffled = list(words)
        random.shuffle(shuffled)
        if count is None or count >= len(shuffled):
            return shuffled
        return shuffled[:count]

    @staticmethod
    def _build_tasks(
        selected_words: list[WordEntry],
        pool: list[WordEntry],
        types: list[QuizType],
    ) -> list[QuizTask]:
        tasks: list[QuizTask] = []
        for index, word in enumerate(selected_words):
            quiz_type = types[index % len(types)]
            generator = GENERATORS[quiz_type]
            try:
                tasks.append(generator.generate(word, pool))
            except QuizError:
                continue
        return tasks
