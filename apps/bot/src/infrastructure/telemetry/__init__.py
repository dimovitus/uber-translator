"""Observability — delegates to structured logger."""

from infrastructure.logging import get_logger, setup_logging

__all__ = ["get_logger", "setup_logging", "setup_telemetry"]


def setup_telemetry(service_name: str) -> None:
    logger = get_logger("telemetry")
    logger.info("Telemetry initialized", extra={"service": service_name})
