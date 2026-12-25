"""Authentication dependencies. Parent and child tokens are separate and cannot be swapped."""

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.content.loader import Registry
from app.core.security import decode_token
from app.db.session import get_db
from app.models import ChildProfile, Parent

_bearer = HTTPBearer(auto_error=False)


def _unauthorised() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED,
                         detail={"code": "unauthenticated", "message": "Please sign in again"},
                         headers={"WWW-Authenticate": "Bearer"})


def registry_of(request: Request) -> Registry:
    return request.app.state.registry


def current_parent(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
                   db: Session = Depends(get_db)) -> Parent:
    if credentials is None:
        raise _unauthorised()
    try:
        payload = decode_token(credentials.credentials, "parent")
    except jwt.PyJWTError as exc:
        raise _unauthorised() from exc
    parent = db.get(Parent, payload["sub"])
    if parent is None:
        raise _unauthorised()
    return parent


def current_child(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
                  db: Session = Depends(get_db)) -> ChildProfile:
    if credentials is None:
        raise _unauthorised()
    try:
        payload = decode_token(credentials.credentials, "child")
    except jwt.PyJWTError as exc:
        raise _unauthorised() from exc
    child = db.get(ChildProfile, payload["sub"])
    if child is None or child.parent_id != payload.get("pid"):
        raise _unauthorised()
    return child
