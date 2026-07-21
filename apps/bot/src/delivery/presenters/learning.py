"""Unified learning session messages (review + game tasks)."""

from domain.services.learning_progress import LearningProgressResult


class LearningPresenter:
    @staticmethod
    def start_with_review(*, card_count: int) -> str:
        return (
            "🎯 Начать обучение\n\n"
            f"Этап 1 — повторение: {card_count} карточек по расписанию.\n"
            "После этого — игровые задания по словам."
        )

    @staticmethod
    def start_tasks_only() -> str:
        return (
            "🎯 Начать обучение\n\n"
            "Карточек к повторению нет — сразу переходим к заданиям."
        )

    @staticmethod
    def review_progress(index: int, total: int) -> str:
        return f"🎯 Обучение · Повторение {index}/{total}"

    @staticmethod
    def transition_to_tasks() -> str:
        return "✅ Повторение завершено.\n\nЭтап 2 — игровые задания по словам."

    @staticmethod
    def empty_words() -> str:
        return "Нет слов для обучения. Добавьте слова через «➕ Добавить слово»."

    @staticmethod
    def all_words_learned() -> str:
        return (
            "🎓 Все слова выучены!\n\n"
            "Добавьте новые через «➕ Добавить слово» или повторите выученные позже."
        )

    @staticmethod
    def progress_lines(learning: LearningProgressResult | None) -> list[str]:
        if learning is None:
            return []
        lines: list[str] = []
        if learning.just_learned:
            lines.append("🎓 Слово выучено! Больше не будет появляться в заданиях.")
        elif learning.demoted_from_learned:
            lines.append("Слово снова в обучении.")
        elif 0 < learning.correct_answers < learning.threshold:
            lines.append(f"Прогресс к выученному: {learning.correct_answers}/{learning.threshold}")
        return lines
