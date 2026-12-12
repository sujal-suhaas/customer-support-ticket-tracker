from __future__ import annotations

import jwt
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.core.security import decode_session_token
from app.db import get_db
from app.models import User


def _unauthenticated() -> AppError:
    return AppError(401, "unauthenticated", "Authentication required")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise _unauthenticated()

    try:
        user_id = decode_session_token(token, settings.secret_key)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise _unauthenticated() from None

    user = db.get(User, user_id)
    if user is None:
        raise _unauthenticated()
    return user


def require_agent(user: User = Depends(get_current_user)) -> User:
    if user.role != "agent":
        raise AppError(403, "forbidden", "Forbidden")
    return user
