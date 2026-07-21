"""Tests for timezone helpers on Windows-like environments."""

from datetime import UTC, datetime
from unittest.mock import patch

from shared.timezone import resolve_timezone, to_local


def test_resolve_timezone_utc_without_zoneinfo_data():
    with patch("shared.timezone.ZoneInfo", side_effect=Exception("no tzdata")):
        tz = resolve_timezone("UTC")
    assert tz is UTC


def test_to_local_falls_back_to_utc_when_timezone_unknown():
    with patch("shared.timezone.ZoneInfo", side_effect=Exception("no tzdata")):
        local = to_local(datetime(2026, 1, 15, 12, 0, tzinfo=UTC), "Europe/Moscow")
    assert local.tzinfo is UTC
    assert local.hour == 12
