"""Card message formatting."""

from domain.entities import Card


class CardPresenter:
    @staticmethod
    def format_front(card: Card) -> str:
        return f"📝 {card.term}"

    @staticmethod
    def format_back(card: Card) -> str:
        parts = [f"📝 {card.term}", f"→ {card.translation}"]
        if card.example_sentence:
            parts.append(f"Пример: {card.example_sentence}")
        return "\n".join(parts)
