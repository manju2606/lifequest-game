"""Parent accounts, consent, child profiles, export and deletion."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainError
from app.core.security import hash_password
from app.core.time import utcnow
from app.db.session import new_id
from app.models import Achievement, Consent, ChildProfile, LedgerEntry, Mastery, Parent, PlaySession, QuestProgress
from app.services.avatar import DEFAULT_AVATAR, validate_avatar, validate_nickname

CONSENT_VERSION = "2026-12-v1"
CONSENT_TEXT = (
    "I am the parent or legal guardian of the child profile(s) I create. I agree that LifeQuest may store "
    "the nickname, age band, avatar and learning progress I provide, so the game can run and show my child's "
    "progress to me. I can view, export or delete this data at any time. LifeQuest does not show "
    "advertising, sell data, or let children chat with other people."
)
AGE_MIN, AGE_MAX = 5, 15


def _require_consent(consent_version: str, accepted: bool) -> None:
    if not accepted:
        raise DomainError(422, "consent_required", "Parent consent is required")
    if consent_version != CONSENT_VERSION:
        raise DomainError(422, "consent_version_mismatch", f"Current consent version is {CONSENT_VERSION}")


def register_parent(db: Session, email: str, password: str, consent_version: str, accepted: bool) -> Parent:
    _require_consent(consent_version, accepted)
    email = email.strip().lower()
    if db.scalar(select(Parent.id).where(Parent.email == email)):
        raise DomainError(409, "email_exists", "An account with this email already exists")
    now = utcnow()
    parent = Parent(id=new_id(), email=email, password_hash=hash_password(password), created_at=now)
    db.add(parent)
    db.flush()
    db.add(Consent(id=new_id(), parent_id=parent.id, child_id=None, kind="parent_account",
                   version=CONSENT_VERSION, accepted_at=now))
    return parent


def owned_child(db: Session, parent_id: str, child_id: str) -> ChildProfile:
    child = db.get(ChildProfile, child_id)
    # Same answer for "not yours" and "does not exist": no child ids leak across accounts.
    if child is None or child.parent_id != parent_id:
        raise DomainError(404, "child_not_found", "Child profile not found")
    return child


def create_child(db: Session, parent_id: str, nickname: str, age: int, daily_limit_minutes: int | None,
                 consent_version: str, accepted: bool) -> ChildProfile:
    _require_consent(consent_version, accepted)
    if not AGE_MIN <= age <= AGE_MAX:
        raise DomainError(422, "age_out_of_range", f"LifeQuest is for ages {AGE_MIN}–{AGE_MAX}")
    settings = get_settings()
    limit = daily_limit_minutes if daily_limit_minutes is not None else settings.default_daily_limit_minutes
    if not 10 <= limit <= settings.max_daily_limit_minutes:
        raise DomainError(422, "invalid_limit", f"Daily limit must be 10–{settings.max_daily_limit_minutes} minutes")
    child = ChildProfile(id=new_id(), parent_id=parent_id, nickname=validate_nickname(nickname), age=age,
                         avatar_json=json.dumps(DEFAULT_AVATAR, sort_keys=True), daily_limit_minutes=limit,
                         created_at=utcnow())
    db.add(child)
    db.flush()
    db.add(Consent(id=new_id(), parent_id=parent_id, child_id=child.id, kind="child_profile",
                   version=CONSENT_VERSION, accepted_at=utcnow()))
    return child


def avatar_of(child: ChildProfile) -> dict[str, str]:
    return json.loads(child.avatar_json)


def set_avatar(child: ChildProfile, avatar: dict[str, str]) -> dict[str, str]:
    clean = validate_avatar(avatar)
    child.avatar_json = json.dumps(clean, sort_keys=True)
    return clean


def set_daily_limit(child: ChildProfile, minutes: int) -> None:
    settings = get_settings()
    if not 10 <= minutes <= settings.max_daily_limit_minutes:
        raise DomainError(422, "invalid_limit", f"Daily limit must be 10–{settings.max_daily_limit_minutes} minutes")
    child.daily_limit_minutes = minutes


def export_child(db: Session, child: ChildProfile) -> dict:
    """Everything stored about one child, for the parent's data access request."""
    def rows(model, *where):
        return [
            {c.name: getattr(r, c.name).isoformat() if hasattr(getattr(r, c.name), "isoformat") else getattr(r, c.name)
             for c in model.__table__.columns}
            for r in db.scalars(select(model).where(*where)).all()
        ]

    return {
        "profile": {"id": child.id, "nickname": child.nickname, "age": child.age,
                    "avatar": avatar_of(child), "daily_limit_minutes": child.daily_limit_minutes,
                    "created_at": child.created_at.isoformat()},
        "quest_progress": rows(QuestProgress, QuestProgress.child_id == child.id),
        "adventure_ledger": rows(LedgerEntry, LedgerEntry.child_id == child.id),
        "achievements": rows(Achievement, Achievement.child_id == child.id),
        "mastery": rows(Mastery, Mastery.child_id == child.id),
        "play_sessions": rows(PlaySession, PlaySession.child_id == child.id),
        "consents": rows(Consent, Consent.child_id == child.id),
    }


def delete_parent(db: Session, parent: Parent) -> None:
    """Removes the account, every child profile and all dependent records (cascade)."""
    db.delete(parent)
