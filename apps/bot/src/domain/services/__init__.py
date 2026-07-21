"""Domain services — SRS algorithm, card selection."""

from domain.services.card_selector import CardSelector
from domain.services.review_engine import ReviewEngine

# Backward-compatible alias
SRSAlgorithm = ReviewEngine

__all__ = ["CardSelector", "ReviewEngine", "SRSAlgorithm"]
