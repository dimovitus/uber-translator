"""Study session message formatting."""

from domain.entities import StudySession
from domain.services.learning_progress import LearningProgressResult
from delivery.presenters.learning import LearningPresenter


class StudyPresenter:
    @staticmethod
    def format_session_summary(session: StudySession) -> str:
        minutes, seconds = divmod(session.duration_sec, 60)
        duration = f"{minutes} мин {seconds} сек" if minutes else f"{seconds} сек"
        return (
            "✅ Сессия завершена\n\n"
            f"Повторено карточек: {session.cards_reviewed}\n"
            f"Новых: {session.cards_new}\n"
            f"Длительность: {duration}"
        )

    @staticmethod
    def format_progress(index: int, total: int) -> str:
        return f"Карточка {index}/{total}"

    @staticmethod
    def no_due_cards() -> str:
        return "Нет карточек к повторению. Добавьте слова или вернитесь позже."

    @staticmethod
    def grade_saved(*, interval_days: int, learning: LearningProgressResult | None = None) -> str:
        lines = [f"Сохранено. Следующее повторение через {interval_days} дн."]
        lines.extend(LearningPresenter.progress_lines(learning))
        return "\n".join(lines)
