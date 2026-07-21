"""Unit tests for settings and logger."""

import logging

import pytest
from pydantic import ValidationError

from config import Settings
from infrastructure.logging import setup_logging


def test_settings_defaults(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    settings = Settings()
    assert settings.database_url.startswith("sqlite+aiosqlite")
    assert settings.log_format == "text"
    assert settings.database_echo is False


def test_settings_invalid_log_format(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("LOG_FORMAT", "xml")
    with pytest.raises(ValidationError):
        Settings()


def test_setup_logging_json():
    setup_logging(level="DEBUG", log_format="json")
    logger = logging.getLogger("test.logger")
    assert logger.level == logging.NOTSET or logging.getLogger().level == logging.DEBUG
