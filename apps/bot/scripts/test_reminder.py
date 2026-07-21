"""Quick reminder preview check."""

import asyncio

from config import get_settings
from di.container import create_container
from sqlalchemy import select
from infrastructure.persistence.schema.models import UserModel


async def main() -> int:
    container = create_container(get_settings())
    async with container.database.session_factory() as session:
        result = await session.execute(select(UserModel))
        user = result.scalars().first()
    if user is None:
        print("NO_USERS")
        return 1

    from uuid import UUID

    preview = await container.notification_engine_service.preview_reminder(UUID(user.id))
    print("OK", preview.title if preview else "disabled")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
