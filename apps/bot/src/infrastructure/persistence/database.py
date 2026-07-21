"""Async SQLAlchemy engine and session factory."""

from pathlib import Path

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from infrastructure.logging import get_logger

logger = get_logger(__name__)


class Database:
    """Manages async engine and session lifecycle."""

    def __init__(self, url: str, *, echo: bool = False) -> None:
        self.url = url
        self._ensure_sqlite_directory(url)
        self.engine: AsyncEngine = self._create_engine(url, echo=echo)
        self.session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self.engine,
            expire_on_commit=False,
        )
        logger.info("Database engine initialized", extra={"url": self._safe_url(url)})

    async def dispose(self) -> None:
        await self.engine.dispose()
        logger.info("Database engine disposed")

    @staticmethod
    def _create_engine(url: str, *, echo: bool) -> AsyncEngine:
        kwargs: dict = {"echo": echo}

        if url.endswith(":memory:"):
            kwargs["connect_args"] = {"check_same_thread": False}
            kwargs["poolclass"] = StaticPool

        engine = create_async_engine(url, **kwargs)

        if url.startswith("sqlite"):
            @event.listens_for(engine.sync_engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        return engine

    @staticmethod
    def _ensure_sqlite_directory(url: str) -> None:
        if not url.startswith("sqlite"):
            return

        db_path = url.split("///", maxsplit=1)[-1]
        if db_path == ":memory:":
            return

        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_url(url: str) -> str:
        return url.split("///", maxsplit=1)[-1] if url.startswith("sqlite") else url
