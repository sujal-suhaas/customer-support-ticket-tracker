from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.config import DEFAULT_SESSION_MAX_AGE_SECONDS

_hasher = PasswordHasher()
DUMMY_PASSWORD_HASH = _hasher.hash("dummy-password-for-timing-test")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


TEMPORARY_PASSWORD_LENGTH = 16


def generate_temporary_password() -> str:
    return secrets.token_urlsafe(12)


def create_session_token(
    user_id: int,
    secret_key: str,
    *,
    now: datetime | None = None,
    max_age_seconds: int = DEFAULT_SESSION_MAX_AGE_SECONDS,
) -> str:
    issued_at = now or datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + timedelta(seconds=max_age_seconds)).timestamp()),
    }
    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_session_token(token: str, secret_key: str) -> int:
    payload = jwt.decode(token, secret_key, algorithms=["HS256"])
    subject = payload.get("sub")
    if subject is None:
        raise jwt.InvalidTokenError("Missing subject")
    return int(subject)
