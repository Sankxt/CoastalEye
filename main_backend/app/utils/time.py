
from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_naive() -> datetime:
    """Return UTC time as a naive datetime for legacy timestamp columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ensure_utc(dt: datetime) -> datetime:
    """Ensure a datetime is timezone-aware and normalized to UTC."""
    if dt.tzinfo is None or dt.utcoffset() is None:
        # Assumes naive datetime values represent UTC.
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


def to_iso_format(dt: datetime) -> str:
    """Format a datetime as ISO 8601."""
    return ensure_utc(dt).isoformat()
