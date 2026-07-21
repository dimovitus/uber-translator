"""Delivery-layer exceptions."""

from shared import BotError


class DeliveryError(BotError):
    """Base Telegram delivery error."""


class RateLimitExceeded(DeliveryError):
    """User exceeded request rate limit."""


class UnauthorizedError(DeliveryError):
    """Update has no associated Telegram user."""
