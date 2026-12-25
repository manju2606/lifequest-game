"""UTC helpers. Timestamps are stored as naive UTC for SQLite and PostgreSQL parity."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def today_utc() -> str:
    return utcnow().date().isoformat()
