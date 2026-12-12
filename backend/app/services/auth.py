from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import DUMMY_PASSWORD_HASH, verify_password
from app.models import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def authenticate(self, email: str, password: str) -> User | None:
        user = self.db.scalar(select(User).where(User.email == normalize_email(email)))
        if user is None:
            verify_password(DUMMY_PASSWORD_HASH, password)
            return None
        if not verify_password(user.password_hash, password):
            return None
        return user
