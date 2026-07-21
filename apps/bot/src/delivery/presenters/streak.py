"""Day streak message formatting."""

from domain.value_objects.dashboard import DashboardStreak, StreakDay
from domain.value_objects.streak import StreakUpdateResult


def _plural_days(count: int) -> str:
    n = abs(count) % 100
    n1 = n % 10
    if 11 <= n <= 19:
        return f"{count} дней"
    if n1 == 1:
        return f"{count} день"
    if 2 <= n1 <= 4:
        return f"{count} дня"
    return f"{count} дней"


class StreakPresenter:
    @staticmethod
    def banner(*, current_streak: int, at_risk: bool = False) -> str:
        if current_streak <= 0:
            return "🔥 Начните серию — занимайтесь каждый день!"
        line = f"🔥 Серия: {_plural_days(current_streak)}"
        if at_risk:
            return f"{line}\n⚡ Займитесь сегодня, чтобы не потерять серию!"
        return line

    @staticmethod
    def activity_feedback(result: StreakUpdateResult) -> str | None:
        if result.maintained:
            return None
        if result.extended:
            if result.current_streak in {7, 14, 30, 50, 100, 365}:
                return (
                    f"🔥 {_plural_days(result.current_streak)} подряд!\n"
                    "Отличная веха — так держать!"
                )
            return f"🔥 Серия {_plural_days(result.current_streak)}! Так держать!"
        if result.restarted:
            return "🔥 Серия началась! Занимайтесь каждый день."
        return None

    @staticmethod
    def overview(streak: DashboardStreak, *, at_risk: bool = False) -> str:
        lines = [
            "🔥 Серия дней",
            "",
            StreakPresenter.banner(current_streak=streak.current_streak, at_risk=at_risk),
            f"🏆 Рекорд: {_plural_days(streak.longest_streak)}",
            "",
            "Последние 7 дней:",
            StreakPresenter.week_calendar(streak.calendar[-7:]),
            "",
            "Занятие засчитывается за день, если вы повторили слова, "
            "ответили в обучении или добавили новое слово.",
        ]
        return "\n".join(lines)

    @staticmethod
    def week_calendar(days: list[StreakDay]) -> str:
        if not days:
            return "○ ○ ○ ○ ○ ○ ○"
        marks = " ".join("🔥" if day.studied else "○" for day in days)
        labels = " ".join(StreakPresenter._weekday_label(day.date) for day in days)
        return f"{marks}\n{labels}"

    @staticmethod
    def statistics_line(*, current_streak: int, longest_streak: int) -> str:
        return (
            f"🔥 Серия: {_plural_days(current_streak)} "
            f"(рекорд {_plural_days(longest_streak)})"
        )

    @staticmethod
    def _weekday_label(iso_date: str) -> str:
        from datetime import date

        weekday = date.fromisoformat(iso_date).weekday()
        labels = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")
        return labels[weekday]
