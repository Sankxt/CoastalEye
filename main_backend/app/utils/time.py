from datetime import datetime, timezone

def utc_now() -> datetime:
    """Return UTC naive datetime for seamless database compatibility across asyncpg/SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

def to_iso_format(dt: datetime) -> str:
    """Format datetime as standard ISO 8601 string."""
    return dt.isoformat()
