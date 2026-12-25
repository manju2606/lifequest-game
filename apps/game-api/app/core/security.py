"""Password hashing (PBKDF2-SHA256, stdlib) and signed tokens.

Two token types exist and are never interchangeable:
  * parent tokens (typ=parent) - the adult account; manages children and consent.
  * child tokens  (typ=child)  - issued by a parent for one child profile, short-lived.
"""

import hashlib
import hmac
import secrets
from datetime import timedelta
from typing import Any

import jwt

from app.core.config import get_settings
from app.core.time import utcnow

PBKDF2_ITERATIONS = 600_000
_EPHEMERAL: dict[str, str] = {}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "pbkdf2_sha256":
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
    return hmac.compare_digest(candidate.hex(), digest_hex)


def _signing_key() -> str:
    settings = get_settings()
    if settings.secret_key:
        return settings.secret_key
    if settings.environment in {"local", "test"}:
        if "key" not in _EPHEMERAL:
            _EPHEMERAL["key"] = secrets.token_urlsafe(48)
        return _EPHEMERAL["key"]
    raise RuntimeError("LQ_SECRET_KEY must be set outside local and test environments")


def create_token(subject: str, typ: str, minutes: int, **claims: Any) -> str:
    now = utcnow()
    payload = {"sub": subject, "typ": typ, "iat": now, "exp": now + timedelta(minutes=minutes), **claims}
    return jwt.encode(payload, _signing_key(), algorithm="HS256")


def decode_token(token: str, expected_typ: str) -> dict[str, Any]:
    payload = jwt.decode(token, _signing_key(), algorithms=["HS256"])
    if payload.get("typ") != expected_typ:
        raise jwt.InvalidTokenError("wrong token type")
    return payload
