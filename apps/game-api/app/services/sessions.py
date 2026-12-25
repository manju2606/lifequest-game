"""Daily play-time limits, enforced by the server (a client timer alone is not a control)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.core.time import today_utc
from app.db.session import new_id
from app.models import ChildProfile, PlaySession

MAX_HEARTBEAT_SECONDS = 60


def _today_row(db: Session, child: ChildProfile) -> PlaySession:
    day = today_utc()
    row = db.scalar(select(PlaySession).where(PlaySession.child_id == child.id, PlaySession.day == day))
    if row is None:
        row = PlaySession(id=new_id(), child_id=child.id, day=day, seconds_used=0)
        db.add(row)
        db.flush()
    return row


def remaining_seconds(db: Session, child: ChildProfile) -> int:
    used = db.scalar(select(PlaySession.seconds_used).where(
        PlaySession.child_id == child.id, PlaySession.day == today_utc())) or 0
    return max(0, child.daily_limit_minutes * 60 - used)


def status(db: Session, child: ChildProfile) -> dict:
    row = _today_row(db, child)
    limit = child.daily_limit_minutes * 60
    return {"used_seconds": row.seconds_used, "limit_seconds": limit,
            "remaining_seconds": max(0, limit - row.seconds_used)}


def heartbeat(db: Session, child: ChildProfile, seconds: int) -> dict:
    if not 1 <= seconds <= MAX_HEARTBEAT_SECONDS:
        raise DomainError(422, "invalid_heartbeat", f"Heartbeat must be 1–{MAX_HEARTBEAT_SECONDS} seconds")
    if remaining_seconds(db, child) <= 0:
        raise DomainError(403, "time_limit_reached", "Today's play time is finished. See you tomorrow!")
    row = _today_row(db, child)
    row.seconds_used += seconds
    return status(db, child)
