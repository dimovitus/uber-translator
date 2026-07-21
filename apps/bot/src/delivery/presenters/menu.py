"""Menu and welcome message formatting."""

from delivery.presenters.streak import StreakPresenter
from domain.entities import Deck, User, WordEntry
from domain.value_objects.dashboard import DashboardRetention, DashboardStatistics, DashboardStreak, ProblemCard


class MenuPresenter:
    @staticmethod
    def welcome(
        user: User,
        *,
        is_new: bool,
        current_streak: int = 0,
        streak_at_risk: bool = False,
    ) -> str:
        name = user.first_name or user.username or "друг"
        streak_line = StreakPresenter.banner(current_streak=current_streak, at_risk=streak_at_risk)
        if is_new:
            return (
                f"Привет, {name}! 👋\n\n"
                "Добро пожаловать в Vocab Bot — бот для изучения иностранных слов.\n"
                "Просто отправьте слово (en или ru) — перевод и примеры добавятся автоматически.\n"
                "Аккаунт создан. Выберите действие в меню или введите /help.\n\n"
                f"{streak_line}"
            )
        return (
            f"С возвращением, {name}! 👋\n\n"
            "Выберите действие в меню или просто отправьте слово — "
            "бот переведёт, покажет примеры и добавит слово в колоду.\n\n"
            f"{streak_line}"
        )

    @staticmethod
    def main_menu_hint() -> str:
        return "Главное меню:"

    @staticmethod
    def feature_unavailable(feature: str) -> str:
        return f"«{feature}» скоро будет доступно."

    @staticmethod
    def fsm_prompt_add_word() -> str:
        return (
            "Введите слово для добавления.\n\n"
            "Перевод и примеры подставятся автоматически (ru ↔ en).\n"
            "Вручную: слово — перевод\n\n"
            "/cancel — отмена"
        )

    @staticmethod
    def fsm_prompt_create_deck() -> str:
        return "Введите название новой колоды.\n\n/cancel — отмена"

    @staticmethod
    def fsm_cancelled() -> str:
        return "Действие отменено."

    @staticmethod
    def rate_limit_exceeded() -> str:
        return "Слишком много запросов. Подождите немного и попробуйте снова."

    @staticmethod
    def generic_error() -> str:
        return "Произошла ошибка. Попробуйте позже или нажмите /start."

    @staticmethod
    def word_added(entry: WordEntry) -> str:
        return (
            f"✅ Добавлено: «{entry.term}» — {entry.translation}\n"
            f"Колода: {entry.deck_name}"
        )

    @staticmethod
    def word_translation(entry: WordEntry) -> str:
        return f"📖 «{entry.term}» — {entry.translation}"

    @staticmethod
    def deck_created(deck: Deck) -> str:
        return f"✅ Колода «{deck.name}» создана ({deck.source_lang} → {deck.target_lang})."

    @staticmethod
    def decks_list(decks: list[Deck]) -> str:
        if not decks:
            return "У вас пока нет колод."
        lines = [f"• {deck.name} — {deck.card_count} слов" for deck in decks]
        return "Ваши колоды:\n" + "\n".join(lines)

    @staticmethod
    def statistics(stats: DashboardStatistics) -> str:
        return (
            "📊 Статистика\n\n"
            f"{StreakPresenter.statistics_line(current_streak=stats.current_streak, longest_streak=stats.longest_streak)}\n"
            f"XP: {stats.total_xp}\n"
            f"Выучено слов: {stats.cards_learned}\n"
            f"Всего слов: {stats.total_cards}\n"
            f"К повторению: {stats.due_cards}\n"
            f"Повторов сегодня: {stats.reviews_today}\n"
            f"Точность (7 дней): {stats.accuracy_7d * 100:.0f}%"
        )

    @staticmethod
    def statistics_full(
        stats: DashboardStatistics,
        retention: DashboardRetention,
        problems: list[ProblemCard],
        streak: DashboardStreak,
    ) -> str:
        base = MenuPresenter.statistics(stats)
        active_days = sum(1 for day in streak.calendar if day.reviews > 0)
        calendar = StreakPresenter.week_calendar(streak.calendar)
        problem_lines = (
            "\n".join(f"• {card.term} (ошибок: {card.lapses})" for card in problems)
            if problems
            else "• нет"
        )
        return (
            f"{base}\n\n"
            f"Календарь серии (7 дней):\n{calendar}\n\n"
            f"Retention: {retention.retention_rate * 100:.0f}%\n"
            f"Lapse rate: {retention.lapse_rate * 100:.0f}%\n"
            f"Активных дней (7d): {active_days}\n\n"
            f"Сложные слова:\n{problem_lines}"
        )

    @staticmethod
    def settings_summary(settings) -> str:
        from delivery.presenters.ai_settings import AISettingsPresenter

        reminders = "вкл" if settings.reminders_enabled else "выкл"
        ai_line = AISettingsPresenter.connection_line(settings)
        return (
            "⚙️ Настройки\n\n"
            f"Язык интерфейса: {settings.ui_language}\n"
            f"Родной язык: {settings.native_language}\n"
            f"Изучаемый язык: {settings.learning_language}\n"
            f"Напоминания: {reminders} ({settings.reminder_time}, {settings.timezone})\n"
            f"Лимит новых слов/день: {settings.daily_new_limit}\n"
            f"Лимит повторений/день: {settings.daily_review_limit}\n"
            f"AI: {ai_line}"
        )

    @staticmethod
    def settings_reminders_toggled(enabled: bool) -> str:
        state = "включены" if enabled else "выключены"
        return f"Напоминания {state}."

    @staticmethod
    def quiz_empty_words() -> str:
        return "Нет слов для quiz. Добавьте слова через «➕ Добавить слово»."

    @staticmethod
    def quiz_question(prompt: str, *, index: int, total: int, hint: str | None) -> str:
        hint_line = f"\n{hint}" if hint else ""
        return f"Вопрос {index}/{total}\n\nПереведите: «{prompt}»{hint_line}"

    @staticmethod
    def quiz_answer_feedback(
        *,
        is_correct: bool,
        correct_answer: str,
        learning=None,
    ) -> str:
        from delivery.presenters.learning import LearningPresenter

        lines: list[str] = []
        if is_correct:
            lines.append("✅ Верно!")
        else:
            lines.append(f"❌ Неверно. Правильный ответ: {correct_answer}")
        lines.extend(LearningPresenter.progress_lines(learning))
        return "\n".join(lines)

    @staticmethod
    def quiz_summary(*, correct: int, total: int) -> str:
        return f"Quiz завершён: {correct}/{total} правильных ответов."

    @staticmethod
    def help_text() -> str:
        return (
            "📖 Справка\n\n"
            "Команды:\n"
            "/start — запуск и главное меню\n"
            "/help — эта справка\n"
            "💬 Просто отправьте слово — авто-перевод и добавление в колоду\n"
            "/add — добавить слово (или /add hello — перевод)\n"
            "/delete — удалить слово (или /delete hello)\n"
            "/find — найти слово в словаре\n"
            "/my — список ваших слов\n"
            "/quiz — короткая викторина\n"
            "/learn — начать обучение (повторение + задания)\n"
            "/dontknow — не знаю ответ (во время задания)\n"
            "/review — то же, что /learn\n"
            "/game — то же, что /learn\n"
            "/stats — статистика обучения\n"
            "/streak — серия дней (как в Duolingo)\n"
            "/settings — настройки\n"
            "/ai — AI-подсказки для слова (ключ в ⚙️ → Подключения AI)\n"
            "/reminder — превью напоминания\n"
            "/menu — вернуться в меню\n"
            "/cancel — отменить текущее действие"
        )

    @staticmethod
    def words_list(words: list[WordEntry], *, limit: int = 20) -> str:
        if not words:
            return "📚 Словарь пуст.\n\nДобавьте слово: /add"
        lines = [f"• {entry.term} — {entry.translation}" for entry in words[:limit]]
        text = "📚 Мои слова:\n" + "\n".join(lines)
        if len(words) > limit:
            text += f"\n\n… показано {limit} из {len(words)}. Используйте /find для поиска."
        text += "\n\nУдалить: /delete слово"
        return text

    @staticmethod
    def search_results(query: str, words: list[WordEntry]) -> str:
        if not words:
            return f"🔍 По запросу «{query}» ничего не найдено."
        lines = [f"• {entry.term} — {entry.translation} ({entry.deck_name})" for entry in words]
        return f"🔍 Результаты для «{query}»:\n" + "\n".join(lines)

    @staticmethod
    def word_deleted(entry: WordEntry) -> str:
        return f"🗑 Удалено: «{entry.term}» — {entry.translation}"

    @staticmethod
    def fsm_prompt_delete_word() -> str:
        return (
            "Введите слово или перевод для удаления.\n\n"
            "Можно указать точное слово: /delete conclusion\n\n"
            "/cancel — отмена"
        )

    @staticmethod
    def delete_word_picker(*, count: int) -> str:
        return (
            f"🗑 Удаление слова\n\n"
            f"Выберите слово из списка ({count}) или введите: /delete слово"
        )

    @staticmethod
    def fsm_prompt_find() -> str:
        return "Введите слово или перевод для поиска.\n\n/cancel — отмена"
