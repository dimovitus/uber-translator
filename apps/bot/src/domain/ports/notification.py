"""Notification sender port."""

from typing import Protocol

from domain.entities import ReminderNotification


class INotificationSender(Protocol):
    async def send(self, notification: ReminderNotification) -> None: ...
