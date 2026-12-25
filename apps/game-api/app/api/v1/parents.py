from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_parent, registry_of
from app.content.loader import Registry
from app.core.config import get_settings
from app.core.ratelimit import login_limiter
from app.core.security import create_token, verify_password
from app.db.session import get_db
from app.models import ChildProfile, Parent
from app.schemas import (
    ChildCreateIn, ChildOut, ChildUpdateIn, LoginIn, ParentOut, ParentRegisterIn, PlayTokenOut, TokenOut,
)
from app.services import accounts, quests
from app.services.sessions import status as session_status

router = APIRouter(prefix="/parents", tags=["parents"])


def _child_out(child: ChildProfile) -> ChildOut:
    return ChildOut(id=child.id, nickname=child.nickname, age=child.age, avatar=accounts.avatar_of(child),
                    daily_limit_minutes=child.daily_limit_minutes, created_at=child.created_at)


@router.post("/register", response_model=ParentOut, status_code=201)
def register(payload: ParentRegisterIn, db: Session = Depends(get_db)):
    parent = accounts.register_parent(db, payload.email, payload.password, payload.consent_version,
                                      payload.consent_accepted)
    db.commit()
    return parent


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    client = request.client.host if request.client else "unknown"
    if not login_limiter.allow(f"parent-login:{client}", get_settings().login_rate_limit_per_minute):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            detail={"code": "rate_limited", "message": "Too many attempts. Try again in a minute."})
    parent = db.scalar(select(Parent).where(Parent.email == payload.email.strip().lower()))
    if parent is None or not verify_password(payload.password, parent.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            detail={"code": "invalid_credentials", "message": "Email or password is incorrect"})
    settings = get_settings()
    return TokenOut(access_token=create_token(parent.id, "parent", settings.parent_token_minutes),
                    expires_in_seconds=settings.parent_token_minutes * 60)


@router.get("/me", response_model=ParentOut)
def me(parent: Parent = Depends(current_parent)):
    return parent


@router.delete("/me", status_code=204)
def delete_account(parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    accounts.delete_parent(db, parent)
    db.commit()


@router.get("/children", response_model=list[ChildOut])
def list_children(parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    children = db.scalars(select(ChildProfile).where(ChildProfile.parent_id == parent.id)
                          .order_by(ChildProfile.created_at)).all()
    return [_child_out(c) for c in children]


@router.post("/children", response_model=ChildOut, status_code=201)
def create_child(payload: ChildCreateIn, parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    child = accounts.create_child(db, parent.id, payload.nickname, payload.age, payload.daily_limit_minutes,
                                  payload.consent_version, payload.consent_accepted)
    db.commit()
    return _child_out(child)


@router.patch("/children/{child_id}", response_model=ChildOut)
def update_child(child_id: str, payload: ChildUpdateIn, parent: Parent = Depends(current_parent),
                 db: Session = Depends(get_db)):
    child = accounts.owned_child(db, parent.id, child_id)
    if payload.daily_limit_minutes is not None:
        accounts.set_daily_limit(child, payload.daily_limit_minutes)
    if payload.avatar is not None:
        accounts.set_avatar(child, payload.avatar.model_dump())
    db.commit()
    return _child_out(child)


@router.delete("/children/{child_id}", status_code=204)
def delete_child(child_id: str, parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    child = accounts.owned_child(db, parent.id, child_id)
    db.delete(child)
    db.commit()


@router.get("/children/{child_id}/export")
def export_child(child_id: str, parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    child = accounts.owned_child(db, parent.id, child_id)
    return accounts.export_child(db, child)


@router.get("/children/{child_id}/progress")
def child_progress(child_id: str, parent: Parent = Depends(current_parent), db: Session = Depends(get_db),
                   registry: Registry = Depends(registry_of)):
    child = accounts.owned_child(db, parent.id, child_id)
    return {
        "child": _child_out(child),
        "adventure": quests.adventure_totals(db, child),
        "mastery": quests.mastery_view(db, child),
        "achievements": quests.achievements_view(db, registry, child),
        "quests": quests.quest_states(db, registry, child),
        "today": session_status(db, child),
    }


@router.post("/children/{child_id}/play-token", response_model=PlayTokenOut)
def play_token(child_id: str, parent: Parent = Depends(current_parent), db: Session = Depends(get_db)):
    """The parent starts a play session for one child. The child token is short-lived."""
    child = accounts.owned_child(db, parent.id, child_id)
    settings = get_settings()
    token = create_token(child.id, "child", settings.child_token_minutes, pid=parent.id)
    return PlayTokenOut(access_token=token, expires_in_seconds=settings.child_token_minutes * 60,
                        child_id=child.id)



