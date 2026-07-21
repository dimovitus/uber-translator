"""Notification log repository."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from infrastructure.persistence.repositories.base import BaseRepository
from infrastructure.persistence.schema.models import NotificationLogModel


class NotificationLogRepository(BaseRepository):
    async def was_sent(self, user_id: UUID, notification_type: str, local_date: str) -> bool:
        async with self._session_factory() as session:
            result = await session.execute(
                select(NotificationLogModel).where(
                    NotificationLogModel.user_id == str(user_id),
                    NotificationLogModel.notification_type == notification_type,
                    NotificationLogModel.local_date == local_date,
                ),
            )
            return result.scalar_one_or_none() is not None

    async def log_sent(
        self,
        user_id: UUID,
        notification_type: str,
        local_date: str,
        sent_at: datetime,
    ) -> None:
        inserted = await self.try_log_sent(user_id, notification_type, local_date, sent_at)
        if not inserted:
            return

    async def try_log_sent(
        self,
        user_id: UUID,
        notification_type: str,
        local_date: str,
        sent_at: datetime,
    ) -> bool:
        async with self._session_factory() as session:
            session.add(
                NotificationLogModel(
                    id=str(uuid4()),
                    user_id=str(user_id),
                    notification_type=notification_type,
                    local_date=local_date,
                    sent_at=sent_at,
                ),
            )
            try:
                await session.commit()
                return True
            except IntegrityError:
                await session.rollback()
                return False
