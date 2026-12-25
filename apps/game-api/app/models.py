"""ORM models. Child data lives behind the parent account and is removed with it (ON DELETE CASCADE).

Adventure progression (XP, stars, achievements) and learning mastery (skill accuracy) are separate
tables on purpose: purchases or adventure rewards must never change mastery.
"""

from datetime import datetime

from sqlalchemy import (
    DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.db.session import Base, new_id


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime, default=utcnow, nullable=False)


class Parent(Base):
    __tablename__ = "parents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(400), nullable=False)
    created_at: Mapped[datetime] = _created()


class ChildProfile(Base):
    __tablename__ = "child_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    parent_id: Mapped[str] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), nullable=False, index=True)
    # Nickname only: letters and spaces, set by the parent. No surname, contact details or photos.
    nickname: Mapped[str] = mapped_column(String(20), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)  # 5..15
    avatar_json: Mapped[str] = mapped_column(Text, nullable=False)
    daily_limit_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = _created()


class Consent(Base):
    """Immutable record of a parent's acceptance of a consent text version."""

    __tablename__ = "consents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    parent_id: Mapped[str] = mapped_column(ForeignKey("parents.id", ondelete="CASCADE"), nullable=False, index=True)
    child_id: Mapped[str | None] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=True)
    kind: Mapped[str] = mapped_column(String(30), nullable=False)  # parent_account | child_profile
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    accepted_at: Mapped[datetime] = _created()


class QuestProgress(Base):
    __tablename__ = "quest_progress"
    __table_args__ = (UniqueConstraint("child_id", "quest_id", name="uq_child_quest"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    child_id: Mapped[str] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    quest_id: Mapped[str] = mapped_column(String(80), nullable=False)
    quest_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # ACTIVE | COMPLETED
    stage_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    collected_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    started_at: Mapped[datetime] = _created()
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LedgerEntry(Base):
    """Adventure progression only (XP and stars). Append-only."""

    __tablename__ = "adventure_ledger"
    __table_args__ = (Index("ix_ledger_child", "child_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    child_id: Mapped[str] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)  # XP | STAR
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = _created()


class Achievement(Base):
    __tablename__ = "achievements_earned"
    __table_args__ = (UniqueConstraint("child_id", "achievement_id", name="uq_child_achievement"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    child_id: Mapped[str] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id: Mapped[str] = mapped_column(String(80), nullable=False)
    awarded_at: Mapped[datetime] = _created()


class Mastery(Base):
    """Learning mastery per skill. Never written by adventure rewards or purchases."""

    __tablename__ = "mastery"
    __table_args__ = (UniqueConstraint("child_id", "skill", name="uq_child_skill"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    child_id: Mapped[str] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill: Mapped[str] = mapped_column(String(80), nullable=False)
    correct: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PlaySession(Base):
    __tablename__ = "play_sessions"
    __table_args__ = (UniqueConstraint("child_id", "day", name="uq_child_day"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    child_id: Mapped[str] = mapped_column(ForeignKey("child_profiles.id", ondelete="CASCADE"), nullable=False)
    day: Mapped[str] = mapped_column(String(10), nullable=False)  # YYYY-MM-DD, UTC
    seconds_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
