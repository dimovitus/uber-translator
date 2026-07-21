"""Quiz task generators."""

import random
import re
from abc import ABC, abstractmethod
from uuid import uuid4

from domain.entities import QuizTask, WordEntry
from domain.errors import QuizError
from domain.services.distractors import build_russian_choice_options, pick_translation_distractors
from domain.value_objects.quiz import QuizType
from shared.lang import is_valid_study_pair


class QuizGenerator(ABC):
    quiz_type: QuizType

    @abstractmethod
    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask: ...

    @staticmethod
    def _require_valid_pair(word: WordEntry) -> None:
        if not is_valid_study_pair(word.term, word.translation):
            raise QuizError(f"Word '{word.term}' has invalid translation for quiz")


class MultipleChoiceGenerator(QuizGenerator):
    quiz_type = QuizType.MULTIPLE_CHOICE

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        options = build_russian_choice_options(word, pool, count=4)
        if len(options) < 2:
            raise QuizError(f"Not enough Russian options for '{word.term}'")

        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=word.term,
            correct_answer=word.translation,
            options=options,
            hint="Выберите перевод на русский",
        )


class TypingGenerator(QuizGenerator):
    quiz_type = QuizType.TYPING

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=word.term,
            correct_answer=word.translation,
            hint="Напишите перевод на русский",
        )


class ReverseTranslationGenerator(QuizGenerator):
    quiz_type = QuizType.REVERSE

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=word.term,
            correct_answer=word.translation,
            hint="Напишите перевод на русский",
        )


class ReverseChoiceGenerator(QuizGenerator):
    quiz_type = QuizType.REVERSE_CHOICE

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        options = build_russian_choice_options(word, pool, count=4)
        if len(options) < 2:
            raise QuizError(f"Not enough Russian options for '{word.term}'")

        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=word.term,
            correct_answer=word.translation,
            options=options,
            hint="Выберите перевод на русский",
        )


class TrueFalseGenerator(QuizGenerator):
    quiz_type = QuizType.TRUE_FALSE

    TRUE_OPTION = "✅ Верно"
    FALSE_OPTION = "❌ Неверно"

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        is_true = random.choice([True, False])
        if is_true:
            statement = f"«{word.term}» — «{word.translation}»"
            correct = self.TRUE_OPTION
        else:
            wrong = pick_translation_distractors(word, pool, count=1)[0]
            statement = f"«{word.term}» — «{wrong}»"
            correct = self.FALSE_OPTION

        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=statement,
            correct_answer=correct,
            options=[self.TRUE_OPTION, self.FALSE_OPTION],
            hint="Верно ли утверждение?",
        )


class AudioGenerator(QuizGenerator):
    quiz_type = QuizType.AUDIO

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=word.term,
            correct_answer=word.translation,
            audio_url=word.audio_url,
            hint="Напишите перевод на русский" if word.audio_url else "Прочитайте слово и напишите перевод на русский",
        )


class ContextGenerator(QuizGenerator):
    quiz_type = QuizType.CONTEXT

    def generate(self, word: WordEntry, pool: list[WordEntry]) -> QuizTask:
        self._require_valid_pair(word)
        prompt, correct = self._build_prompt(word)
        return QuizTask(
            id=uuid4(),
            word_id=word.id,
            type=self.quiz_type.value,
            prompt=prompt,
            correct_answer=correct,
            context=prompt,
            hint=None,
        )

    def _build_prompt(self, word: WordEntry) -> tuple[str, str]:
        blank = "______"
        term = word.term.strip()
        translation = word.translation.strip()

        if word.example_sentence:
            pattern = re.compile(re.escape(word.term), re.IGNORECASE)
            if pattern.search(word.example_sentence):
                sentence = pattern.sub(blank, word.example_sentence, count=1)
                return sentence, translation

        return f"«{term}» → {blank}", translation


GENERATORS: dict[QuizType, QuizGenerator] = {
    QuizType.MULTIPLE_CHOICE: MultipleChoiceGenerator(),
    QuizType.REVERSE_CHOICE: ReverseChoiceGenerator(),
    QuizType.TRUE_FALSE: TrueFalseGenerator(),
    QuizType.TYPING: TypingGenerator(),
    QuizType.REVERSE: ReverseTranslationGenerator(),
    QuizType.AUDIO: AudioGenerator(),
    QuizType.CONTEXT: ContextGenerator(),
}
