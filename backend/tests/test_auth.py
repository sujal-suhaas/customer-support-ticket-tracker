from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.core.auth import require_agent
from app.core.errors import AppError
from app.core.security import create_session_token
from app.core.time import utc_now
from app.db import get_db
from app.main import app
from app.models import User
from app.services.seed import SeedService
from tests.data_helpers import TempDatabase, create_temp_database


@pytest.fixture(scope="module")
def auth_db(tmp_path_factory: pytest.TempPathFactory) -> TempDatabase:
    database = create_temp_database(tmp_path_factory.mktemp("auth-data"))
    with database.session_factory() as session:
        SeedService(session).seed_if_empty()
    yield database
    database.engine.dispose()


@pytest.fixture()
def auth_client(auth_db: TempDatabase):
    def override_db():
        with auth_db.session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def login(client: TestClient, email: str = "agent1@example.com", password: str = "Demo1234!"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_sets_http_only_cookie_and_returns_user(auth_client: TestClient) -> None:
    response = login(auth_client, " Agent1@Example.com ")

    assert response.status_code == 200
    assert response.json()["user"] == {
        "id": 1,
        "name": "Avery Agent",
        "email": "agent1@example.com",
        "role": "agent",
    }
    cookie = response.headers["set-cookie"].lower()
    assert "session=" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/" in cookie
    assert "secure" not in cookie
    assert "password" not in response.text.lower()


def test_bad_email_and_bad_password_have_the_same_response(auth_client: TestClient) -> None:
    bad_email = login(auth_client, "missing@example.com")
    bad_password = login(auth_client, "agent1@example.com", "wrong-password")

    assert bad_email.status_code == 401
    assert bad_password.status_code == 401
    assert bad_email.json() == bad_password.json() == {
        "error": {"code": "invalid_credentials", "message": "Invalid email or password"}
    }


def test_me_requires_a_valid_session(auth_client: TestClient) -> None:
    assert auth_client.get("/api/auth/me").status_code == 401

    auth_client.cookies.set(settings.session_cookie_name, "tampered")
    assert auth_client.get("/api/auth/me").status_code == 401

    assert login(auth_client).status_code == 200
    response = auth_client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "agent1@example.com"


def test_expired_token_is_unauthenticated(auth_client: TestClient) -> None:
    expired = create_session_token(
        1,
        settings.secret_key,
        now=utc_now() - timedelta(days=8),
    )
    auth_client.cookies.set(settings.session_cookie_name, expired)

    response = auth_client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthenticated"


def test_logout_is_idempotent_and_clears_the_cookie(auth_client: TestClient) -> None:
    assert login(auth_client).status_code == 200
    response = auth_client.post("/api/auth/logout")

    assert response.status_code == 204
    assert "session=" in response.headers["set-cookie"]
    assert auth_client.get("/api/auth/me").status_code == 401
    assert auth_client.post("/api/auth/logout").status_code == 204


def test_customer_session_and_agent_gate(auth_client: TestClient) -> None:
    response = login(auth_client, "customer1@example.com")
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "customer"
    assert auth_client.get("/api/auth/me").json()["user"]["role"] == "customer"

    customer = User(name="Customer", email="customer@example.com", password_hash="x", role="customer")
    with pytest.raises(AppError) as exc_info:
        require_agent(customer)
    assert exc_info.value.status_code == 403


def test_login_validation_and_unknown_fields(auth_client: TestClient) -> None:
    empty_password = auth_client.post(
        "/api/auth/login", json={"email": "agent1@example.com", "password": ""}
    )
    extra_field = auth_client.post(
        "/api/auth/login",
        json={"email": "agent1@example.com", "password": "Demo1234!", "admin": True},
    )

    assert empty_password.status_code == 422
    assert extra_field.status_code == 422


def test_seeded_customer_can_login(auth_client: TestClient) -> None:
    response = login(auth_client, "customer3@example.com")
    assert response.status_code == 200
    assert response.json()["user"]["name"] == "Emery Customer"
