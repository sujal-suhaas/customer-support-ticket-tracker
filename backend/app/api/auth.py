from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.core.auth import get_current_user
from app.core.errors import AppError
from app.core.security import create_session_token
from app.db import get_db
from app.models import User
from app.schemas.auth import AuthResponse, LoginRequest, UserResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    user = AuthService(db).authenticate(payload.email, payload.password)
    if user is None:
        raise AppError(401, "invalid_credentials", "Invalid email or password")

    token = create_session_token(user.id, settings.secret_key)
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        samesite="lax",
        path="/",
        secure=False,
    )
    return AuthResponse(user=UserResponse.model_validate(user))


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=False,
    )


@router.get("/me", response_model=AuthResponse)
def me(user: User = Depends(get_current_user)) -> AuthResponse:
    return AuthResponse(user=UserResponse.model_validate(user))
