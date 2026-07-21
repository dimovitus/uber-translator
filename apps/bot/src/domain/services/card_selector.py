"""Card selection for study sessions."""

from domain.entities import CardProgress


class CardSelector:
    """Selects due cards for a study session."""

    def select_due(self, cards: list[CardProgress], limit: int) -> list[CardProgress]:
        if limit <= 0:
            return []
        ordered = sorted(cards, key=lambda progress: progress.due_at)
        return ordered[:limit]
