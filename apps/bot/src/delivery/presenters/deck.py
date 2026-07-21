"""Deck message formatting."""

from domain.entities import CardProgress, CardState, Deck, WordEntry
from shared.defaults import LEARNED_CORRECT_THRESHOLD


def _plural_words(count: int) -> str:
    n = abs(count) % 100
    n1 = n % 10
    if 11 <= n <= 19:
        return f"{count} слов"
    if n1 == 1:
        return f"{count} слово"
    if 2 <= n1 <= 4:
        return f"{count} слова"
    return f"{count} слов"


class DeckPresenter:
    PAGE_SIZE = 10

    @staticmethod
    def decks_menu_title() -> str:
        return "📚 Ваши колоды\n\nВыберите колоду, чтобы посмотреть слова:"

    @staticmethod
    def format_list(decks: list[Deck]) -> str:
        if not decks:
            return "У вас пока нет колод."
        lines = [f"• {deck.name} — {_plural_words(deck.card_count)}" for deck in decks]
        return "Ваши колоды:\n" + "\n".join(lines)

    @staticmethod
    def words_page(
        deck: Deck,
        words: list[WordEntry],
        *,
        page: int,
        total: int,
        page_size: int = PAGE_SIZE,
        progress_map: dict | None = None,
    ) -> str:
        total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
        current_page = min(max(page, 0), total_pages - 1)
        progress_by_id = progress_map or {}

        if total == 0:
            return (
                f"📚 {deck.name}\n\n"
                "Колода пуста.\n\n"
                "Добавьте слово текстом в чат или через «➕ Добавить слово»."
            )

        start_index = current_page * page_size
        lines = []
        for index, entry in enumerate(words):
            progress = progress_by_id.get(entry.id)
            lines.append(
                f"{start_index + index + 1}. {DeckPresenter._format_word_line(entry, progress)}",
            )
        body = "\n".join(lines)
        return (
            f"📚 {deck.name}\n"
            f"Страница {current_page + 1}/{total_pages} · {_plural_words(total)}\n\n"
            f"{body}\n\n"
            "Удалить: /delete слово"
        )

    @staticmethod
    def _format_word_line(entry: WordEntry, progress: CardProgress | None) -> str:
        base = f"{entry.term} — {entry.translation}"
        if progress is None:
            return base
        if progress.state == CardState.LEARNED:
            return f"✅ {base}"
        if progress.correct_answers > 0:
            return f"{base} ({progress.correct_answers}/{LEARNED_CORRECT_THRESHOLD})"
        return base

    @staticmethod
    def deck_button_label(deck: Deck) -> str:
        return f"📖 {deck.name} ({deck.card_count})"
