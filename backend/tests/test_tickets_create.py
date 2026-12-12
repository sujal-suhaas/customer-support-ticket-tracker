from __future__ import annotations

from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import settings
from app.core.security import TEMPORARY_PASSWORD_LENGTH, create_session_token
from app.db import get_db
from app.main import app
from app.models import Ticket, User
from app.schemas.tickets import TicketCreateRequest
from app.services.tickets import TicketService
from tests.data_helpers import TempDatabase, create_temp_database


@dataclass(frozen=True)
class CreateFixture:
    db: TempDatabase
    agent_a: int
    agent_b: int
    customer_a: int


@pytest.fixture()
def create_fixture(tmp_path) -> CreateFixture:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        agent_a = User(
            name="Avery Agent",
            email="agent1@example.com",
            password_hash="x",
            role="agent",
        )
        agent_b = User(
            name="Blake Agent",
            email="agent2@example.com",
            password_hash="x",
            role="agent",
        )
        customer_a = User(
            name="Casey Customer",
            email="customer1@example.com",
            password_hash="x",
            role="customer",
        )
        session.add_all([agent_a, agent_b, customer_a])
        session.flush()
        agent_a_id = agent_a.id
        agent_b_id = agent_b.id
        customer_a_id = customer_a.id
        session.commit()

    yield CreateFixture(
        db=database,
        agent_a=agent_a_id,
        agent_b=agent_b_id,
        customer_a=customer_a_id,
    )
    database.engine.dispose()


@pytest.fixture()
def create_client(create_fixture: CreateFixture):
    def override_db():
        with create_fixture.db.session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def login_as(client: TestClient, user_id: int) -> None:
    client.cookies.clear()
    client.cookies.set(
        settings.session_cookie_name,
        create_session_token(user_id, settings.secret_key),
    )


def ticket_payload(**overrides):
    payload = {
        "title": "Duplicate charge",
        "description": "Charged twice for the same order.",
        "customer_name": "New Customer",
        "customer_email": "new.customer@example.com",
        "priority": "High",
        "category": "Billing",
    }
    payload.update(overrides)
    return payload


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]
    return body["error"]


def counts(db: TempDatabase) -> tuple[int, int]:
    with db.session_factory() as session:
        return (
            session.scalar(select(func.count(User.id))) or 0,
            session.scalar(select(func.count(Ticket.id))) or 0,
        )


def user_by_email(db: TempDatabase, email: str) -> User | None:
    with db.session_factory() as session:
        return session.scalar(select(User).where(func.lower(User.email) == email))


def ticket_rows(db: TempDatabase) -> list[Ticket]:
    with db.session_factory() as session:
        return list(session.scalars(select(Ticket)).all())


def test_new_customer_ticket_is_created_with_trimmed_values(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)

    response = create_client.post(
        "/api/tickets",
        json=ticket_payload(
            title="  Duplicate charge  ",
            description="  Charged twice.  ",
            customer_name="  New Person  ",
            customer_email="  New.Person@Example.COM  ",
            assignee_id=create_fixture.agent_b,
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"ticket", "temporary_password"}

    ticket = body["ticket"]
    assert ticket["title"] == "Duplicate charge"
    assert ticket["description"] == "Charged twice."
    assert ticket["status"] == "Open"
    assert ticket["priority"] == "High"
    assert ticket["category"] == "Billing"
    assert ticket["customer"]["name"] == "New Person"
    assert ticket["customer"]["email"] == "new.person@example.com"
    assert ticket["customer"]["id"] not in {
        create_fixture.agent_a,
        create_fixture.agent_b,
        create_fixture.customer_a,
    }
    assert ticket["assignee"] == {"id": create_fixture.agent_b, "name": "Blake Agent"}
    assert ticket["created_by"] == {"id": create_fixture.agent_a, "name": "Avery Agent"}
    assert ticket["created_at"].endswith("Z")
    assert ticket["updated_at"].endswith("Z")

    password = body["temporary_password"]
    assert isinstance(password, str)
    assert len(password) == TEMPORARY_PASSWORD_LENGTH == 16
    assert all(character.isalnum() or character in "-_" for character in password)
    assert "password_hash" not in response.text.lower()
    assert password not in str(ticket)

    customer = user_by_email(create_fixture.db, "new.person@example.com")
    assert customer is not None
    assert customer.role == "customer"
    assert customer.name == "New Person"
    assert customer.password_hash.startswith("$argon2id$")
    assert customer.password_hash != password

    rows = ticket_rows(create_fixture.db)
    assert len(rows) == 1
    assert rows[0].customer_id == customer.id
    assert rows[0].assignee_id == create_fixture.agent_b
    assert rows[0].created_by_id == create_fixture.agent_a
    assert counts(create_fixture.db) == (4, 1)


def test_temp_password_logs_in_and_is_not_visible_again(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)
    created = create_client.post("/api/tickets", json=ticket_payload()).json()
    password = created["temporary_password"]
    ticket_id = created["ticket"]["id"]

    detail = create_client.get(f"/api/tickets/{ticket_id}")
    assert detail.status_code == 200
    assert password not in detail.text
    assert "temporary_password" not in detail.text
    assert "password_hash" not in detail.text.lower()

    listing = create_client.get("/api/tickets")
    assert listing.status_code == 200
    assert password not in listing.text
    assert "temporary_password" not in listing.text
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == ticket_id

    create_client.cookies.clear()
    login = create_client.post(
        "/api/auth/login",
        json={"email": "NEW.CUSTOMER@example.com", "password": password},
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "customer"
    assert login.json()["user"]["email"] == "new.customer@example.com"

    own_ticket = create_client.get(f"/api/tickets/{ticket_id}")
    assert own_ticket.status_code == 200
    assert own_ticket.json()["id"] == ticket_id

    login_as(create_client, create_fixture.agent_a)
    again = create_client.post("/api/tickets", json=ticket_payload())
    assert again.status_code == 201
    assert again.json()["temporary_password"] is None
    assert counts(create_fixture.db) == (4, 2)


def test_existing_customer_is_reused_without_rename_or_password(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)

    response = create_client.post(
        "/api/tickets",
        json=ticket_payload(
            customer_email="  CUSTOMER1@EXAMPLE.COM  ",
            customer_name="Attempted Rename",
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["temporary_password"] is None
    assert body["ticket"]["customer"] == {
        "id": create_fixture.customer_a,
        "name": "Casey Customer",
        "email": "customer1@example.com",
    }
    assert counts(create_fixture.db) == (before[0], before[1] + 1)

    customer = user_by_email(create_fixture.db, "customer1@example.com")
    assert customer is not None
    assert customer.name == "Casey Customer"
    assert customer.password_hash == "x"


def test_agent_email_is_rejected_and_creates_nothing(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)

    response = create_client.post(
        "/api/tickets",
        json=ticket_payload(
            customer_email=" AGENT1@Example.COM ",
            customer_name="Not A Customer",
        ),
    )

    error = assert_error(response, 409, "email_is_agent")
    assert "agent" in error["message"].lower()
    assert counts(create_fixture.db) == before


@pytest.mark.parametrize("name", [None, "", "   "])
def test_new_customer_requires_a_non_blank_name(
    create_client: TestClient, create_fixture: CreateFixture, name: str | None
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)
    payload = ticket_payload()
    if name is None:
        payload.pop("customer_name")
    else:
        payload["customer_name"] = name

    response = create_client.post("/api/tickets", json=payload)

    error = assert_error(response, 422, "validation_error")
    assert "customer_name" in error["fields"]
    assert counts(create_fixture.db) == before


def test_existing_customer_does_not_require_a_name(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)
    payload = ticket_payload(customer_email="customer1@example.com")
    payload.pop("customer_name")

    response = create_client.post("/api/tickets", json=payload)

    assert response.status_code == 201
    assert response.json()["temporary_password"] is None


@pytest.mark.parametrize(
    ("label", "assignee"),
    [
        ("customer", "customer"),
        ("missing", 999_999),
        ("zero", 0),
        ("negative", -1),
        ("string", "1"),
        ("bool", True),
    ],
)
def test_invalid_assignee_is_rejected_without_writes(
    create_client: TestClient,
    create_fixture: CreateFixture,
    label: str,
    assignee: object,
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)
    value = create_fixture.customer_a if assignee == "customer" else assignee

    response = create_client.post(
        "/api/tickets",
        json=ticket_payload(
            customer_email=f"invalid-{label}@example.com",
            assignee_id=value,
        ),
    )

    error = assert_error(response, 422, "validation_error")
    assert "assignee_id" in error["fields"]
    assert counts(create_fixture.db) == before


@pytest.mark.parametrize("field", ["title", "description", "customer_email", "priority", "category"])
def test_required_fields_are_enforced(
    create_client: TestClient, create_fixture: CreateFixture, field: str
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)
    payload = ticket_payload()
    payload.pop(field)

    response = create_client.post("/api/tickets", json=payload)

    error = assert_error(response, 422, "validation_error")
    assert field in error["fields"]
    assert counts(create_fixture.db) == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", ""),
        ("title", "   "),
        ("title", "x" * 201),
        ("description", ""),
        ("description", "x" * 10_001),
        ("priority", "Critical"),
        ("category", "Other"),
        ("customer_email", "not-an-email"),
    ],
)
def test_invalid_fields_return_field_errors(
    create_client: TestClient,
    create_fixture: CreateFixture,
    field: str,
    value: str,
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)

    response = create_client.post("/api/tickets", json=ticket_payload(**{field: value}))

    error = assert_error(response, 422, "validation_error")
    assert field in error["fields"]
    assert counts(create_fixture.db) == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "In Progress"),
        ("customer_id", 1),
        ("created_by_id", 1),
        ("unexpected", True),
    ],
)
def test_unknown_or_forbidden_fields_are_rejected(
    create_client: TestClient,
    create_fixture: CreateFixture,
    field: str,
    value: object,
) -> None:
    login_as(create_client, create_fixture.agent_a)
    before = counts(create_fixture.db)

    response = create_client.post("/api/tickets", json=ticket_payload(**{field: value}))

    error = assert_error(response, 422, "validation_error")
    assert field in error["fields"]
    assert counts(create_fixture.db) == before


def test_customer_cannot_create_a_ticket(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.customer_a)
    before = counts(create_fixture.db)

    response = create_client.post("/api/tickets", json=ticket_payload())

    assert_error(response, 403, "forbidden")
    assert counts(create_fixture.db) == before


def test_unauthenticated_create_is_rejected(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    before = counts(create_fixture.db)

    response = create_client.post("/api/tickets", json=ticket_payload())

    assert_error(response, 401, "unauthenticated")
    assert counts(create_fixture.db) == before


def test_assignee_is_optional_and_accepts_null(
    create_client: TestClient, create_fixture: CreateFixture
) -> None:
    login_as(create_client, create_fixture.agent_a)

    omitted = create_client.post(
        "/api/tickets",
        json=ticket_payload(customer_email="omitted@example.com"),
    )
    explicit_null = create_client.post(
        "/api/tickets",
        json=ticket_payload(customer_email="explicit-null@example.com", assignee_id=None),
    )

    assert omitted.status_code == 201
    assert explicit_null.status_code == 201
    assert omitted.json()["ticket"]["assignee"] is None
    assert explicit_null.json()["ticket"]["assignee"] is None


def test_concurrent_duplicate_email_is_reused(
    monkeypatch: pytest.MonkeyPatch,
    create_client: TestClient,
    create_fixture: CreateFixture,
) -> None:
    login_as(create_client, create_fixture.agent_a)
    original = TicketService._find_user_by_email
    calls = {"count": 0}

    def flaky_find(self, email):
        calls["count"] += 1
        if calls["count"] == 1:
            return None
        return original(self, email)

    monkeypatch.setattr(TicketService, "_find_user_by_email", flaky_find)
    before = counts(create_fixture.db)

    response = create_client.post(
        "/api/tickets",
        json=ticket_payload(
            customer_email="CUSTOMER1@example.com",
            customer_name="Race Rename",
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["temporary_password"] is None
    assert body["ticket"]["customer"] == {
        "id": create_fixture.customer_a,
        "name": "Casey Customer",
        "email": "customer1@example.com",
    }
    assert counts(create_fixture.db) == (before[0], before[1] + 1)
    customer = user_by_email(create_fixture.db, "customer1@example.com")
    assert customer is not None
    assert customer.name == "Casey Customer"
    assert customer.password_hash == "x"


def test_commit_failure_rolls_back_customer_and_ticket(
    monkeypatch: pytest.MonkeyPatch, create_fixture: CreateFixture
) -> None:
    with create_fixture.db.session_factory() as session:
        agent = session.get(User, create_fixture.agent_a)
        assert agent is not None
        payload = TicketCreateRequest(**ticket_payload())

        def fail_commit(self) -> None:
            raise RuntimeError("commit failed")

        monkeypatch.setattr(TicketService, "_commit", fail_commit)
        with pytest.raises(RuntimeError, match="commit failed"):
            TicketService(session).create_ticket(agent, payload)

    assert counts(create_fixture.db) == (3, 0)
    assert user_by_email(create_fixture.db, "new.customer@example.com") is None
