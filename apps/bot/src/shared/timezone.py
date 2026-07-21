"""Timezone helpers with Windows-safe fallbacks."""

from datetime import UTC, datetime, tzinfo
from zoneinfo import ZoneInfo


def resolve_timezone(name: str) -> tzinfo:
    normalized = (name or "UTC").strip() or "UTC"
    if normalized.upper() in {"UTC", "GMT", "ETC/UTC", "ETC/GMT"}:
        return UTC
    try:
        return ZoneInfo(normalized)
    except Exception:
        return UTC


def to_local(moment_utc: datetime, timezone: str) -> datetime:
    if moment_utc.tzinfo is None:
        moment_utc = moment_utc.replace(tzinfo=UTC)
    return moment_utc.astimezone(resolve_timezone(timezone))


def local_date(moment_utc: datetime, timezone: str) -> str:
    return to_local(moment_utc, timezone).date().isoformat()


def day_start_utc(date_str: str, timezone: str) -> datetime:
    tz = resolve_timezone(timezone)
    local = datetime.fromisoformat(date_str).replace(tzinfo=tz)
    return local.astimezone(UTC)
