"""Game mode — one varied task per word per session."""

from __future__ import annotations

import random
from uuid import uuid4

from domain.entities import QuizSession, QuizTask, WordEntry
from domain.errors import EmptyWordListError, QuizError
from domain.services.quiz_generators import GENERATORS
from domain.value_objects.quiz import QuizType
from shared.lang import filter_valid_word_entries

MAX_GAME_TASKS = 30


class GameModeService:
    """Builds a learning session: one task per word, formats rotate."""

    def create_session(
        self,
        words: list[WordEntry],
        *,
        types: list[QuizType] | None = None,
        max_tasks: int = MAX_GAME_TASKS,
    ) -> QuizSession:
        if not words:
            raise EmptyWordListError("Word list is empty")

        valid_words = filter_valid_word_entries(words)
        if not valid_words:
            raise EmptyWordListError("No words with valid ru/en translations")

        selected_types = list(types or QuizType.game_types())
        random.shuffle(selected_types)

        shuffled_words = list(valid_words)
        random.shuffle(shuffled_words)

        pool = list(valid_words)
        tasks: list[QuizTask] = []

        for word_index, word in enumerate(shuffled_words):
            if len(tasks) >= max_tasks:
                break

            quiz_type = selected_types[word_index % len(selected_types)]
            generator = GENERATORS[quiz_type]
            try:
                tasks.append(generator.generate(word, pool))
            except QuizError:
                continue

        if not tasks:
            raise EmptyWordListError("Could not build game tasks")

        random.shuffle(tasks)
        return QuizSession(
            id=uuid4(),
            tasks=tasks,
            word_count=len({task.word_id for task in tasks}),
            types=[quiz_type.value for quiz_type in selected_types],
        )
