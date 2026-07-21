"""Notification-related value objects."""

from enum import StrEnum


class NotificationType(StrEnum):
    DAILY_REMINDER = "daily_reminder"
    DUE_CARDS = "due_cards"
