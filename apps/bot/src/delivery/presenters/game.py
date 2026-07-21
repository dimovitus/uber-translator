"""Game mode message formatting."""

from domain.services.learning_progress import LearningProgressResult
from domain.value_objects.quiz import QuizType
from delivery.presenters.learning import LearningPresenter

_TYPE_LABELS: dict[str, str] = {
    QuizType.MULTIPLE_CHOICE.value: "Выберите перевод",
    QuizType.REVERSE_CHOICE.value: "Выберите перевод",
    QuizType.TRUE_FALSE.value: "Верно или неверно?",
    QuizType.TYPING.value: "Напишите перевод",
    QuizType.REVERSE.value: "Напишите перевод",
    QuizType.AUDIO.value: "Напишите перевод",
    QuizType.CONTEXT.value: "Вставьте перевод в пропуск",
}

_TYPE_INSTRUCTIONS: dict[str, str] = {
    QuizType.MULTIPLE_CHOICE.value: "Выберите русский перевод.",
    QuizType.REVERSE_CHOICE.value: "Выберите русский перевод.",
    QuizType.TRUE_FALSE.value: "Верно ли утверждение?",
    QuizType.TYPING.value: "Напишите перевод на русский.",
    QuizType.REVERSE.value: "Напишите перевод на русский.",
    QuizType.AUDIO.value: "Напишите перевод на русский.",
    QuizType.CONTEXT.value: "Напишите русский перевод вместо пропуска.",
}

_TEXT_TYPES = {
    QuizType.TYPING.value,
    QuizType.REVERSE.value,
    QuizType.AUDIO.value,
    QuizType.CONTEXT.value,
}


class GamePresenter:
    @staticmethod
    def empty_words() -> str:
        return "Нет слов для игры. Добавьте слова через «➕ Добавить слово»."

    @staticmethod
    def session_header(*, task_count: int, word_count: int, note: str | None = None) -> str:
        lines = ["🎯 Обучение · Этап 2", f"Слов: {word_count} · Заданий: {task_count}"]
        if note:
            lines.insert(1, note)
        return "\n\n".join(lines)

    @staticmethod
    def dont_know_feedback(correct_answer: str, *, scheduled: bool = True) -> str:
        lines = ["❓ Не знаю.", "", f"Правильный ответ: {correct_answer}"]
        if scheduled:
            lines.append("Слово поставлено на повтор.")
        return "\n".join(lines)

    @staticmethod
    def is_text_answer(task_type: str) -> bool:
        return task_type in _TEXT_TYPES

    @staticmethod
    def question(
        task_type: str,
        prompt: str,
        *,
        index: int,
        total: int,
        hint: str | None,
        term: str | None = None,
    ) -> str:
        label = _TYPE_LABELS.get(task_type, "Задание")
        instruction = hint or _TYPE_INSTRUCTIONS.get(task_type, "")
        word_line = f"📌 {term}\n\n" if term and term not in prompt else ""
        body = prompt if task_type == QuizType.TRUE_FALSE.value else f"{word_line}{prompt}"
        footer = (
            "\n\n✏️ Ответ сообщением · /dontknow — не знаю"
            if GamePresenter.is_text_answer(task_type)
            else "\n\n👆 Выберите кнопку · /dontknow — не знаю"
        )
        return f"🎯 {index}/{total} · {label}\n\n{body}\n\n💡 {instruction}{footer}"

    @staticmethod
    def answer_feedback(
        *,
        is_correct: bool,
        correct_answer: str,
        learning: LearningProgressResult | None = None,
    ) -> str:
        lines: list[str] = []
        if is_correct:
            lines.append("✅ Верно! +5 XP")
        else:
            lines.append(f"❌ Неверно. Правильный ответ: {correct_answer}")
        lines.extend(LearningPresenter.progress_lines(learning))
        return "\n".join(lines)

    @staticmethod
    def summary(*, correct: int, total: int, xp_earned: int) -> str:
        accuracy = (correct / total * 100) if total else 0
        return (
            f"🏁 Обучение завершено!\n\n"
            f"Правильно: {correct}/{total} ({accuracy:.0f}%)\n"
            f"Заработано XP: {xp_earned}\n\n"
            "Снова: /learn или «🎯 Начать обучение»"
        )
