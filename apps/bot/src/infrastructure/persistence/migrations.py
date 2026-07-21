"""Apply Alembic migrations on startup."""

from pathlib import Path

from alembic import command
from alembic.config import Config

from infrastructure.logging import get_logger

logger = get_logger(__name__)


def run_migrations(*, alembic_ini: Path | None = None) -> None:
    """Upgrade database schema to the latest revision."""
    root = Path(__file__).resolve().parents[3]
    config_path = alembic_ini or (root / "alembic.ini")
    if not config_path.is_file():
        logger.warning("alembic.ini not found, skipping migrations", extra={"path": str(config_path)})
        return

    logger.info("Running database migrations")
    command.upgrade(Config(str(config_path)), "head")
    logger.info("Database migrations complete")
