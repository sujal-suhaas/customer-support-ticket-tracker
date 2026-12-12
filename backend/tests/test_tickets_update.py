from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.core.security import create_session_token
from app.db import get_db
from app.main import app
from app.models import Ticket, TicketHistory, User
from app.models.constants import STATUS_TRANSITIONS
from tests.data_helpers import TempDatabase, create_temp_database

BASE_TIME = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
STATUSES = ("Open", "In Progress", "Awaiting Customer", "Resolved", "Closed")


@dataclass(frozen=True)
class UpdateFixture:
    db: TempDatabase
    agent_a: int
    agent_b: int
    customer_a: int
    customer_b: int


@pytest.fixture()
def update_fixture(tmp_path) -> UpdateFixture:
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
        customer_b = User(
            name="Drew Customer",
            email="customer2@example.com",
            password_hash="x",
            role="customer",
        )
        session.add_all([agent_a, agent_b, customer_a, customer_b])
        session.flush()
        ids = (agent_a.id, agent_b.id, customer_a.id, customer_b.id)
        session.commit()

    fixture = UpdateFixture(
        db=database,
        agent_a=ids[0],
        agent_b=ids[1],
        customer_a=ids[2],
        customer_b=ids[3],
    )
    yield fixture
    database.engine.dispose()


@pytest.fixture()
def update_client(update_fixture: UpdateFixture):
    def override_db():
        with update_fixture.db.session_factory() as session:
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


def make_ticket(
    fixture: UpdateFixture,
    *,
    status: str = "Open",
    priority: str = "Medium",
    category: str = "General",
    assignee_id: int | None = None,
    title: str = "Original title",
    description: str = "Original description",
) -> int:
    with fixture.db.session_factory() as session:
        ticket = Ticket(
            title=title,
            description=description,
            customer_id=fixture.customer_a,
            assignee_id=assignee_id,
            created_by_id=fixture.agent_a,
            priority=priority,
            status=status,
            category=category,
            created_at=BASE_TIME,
            updated_at=BASE_TIME,
        )
        session.add(ticket)
        session.commit()
        return ticket.id


def ticket_values(fixture: UpdateFixture, ticket_id: int) -> dict:
    with fixture.db.session_factory() as session:
        ticket = session.get(Ticket, ticket_id)
        assert ticket is not None
        return {
            "title": ticket.title,
            "description": ticket.description,
            "status": ticket.status,
            "priority": ticket.priority,
            "category": ticket.category,
            "assignee_id": ticket.assignee_id,
            "customer_id": ticket.customer_id,
            "created_by_id": ticket.created_by_id,
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
        }


def history_rows(fixture: UpdateFixture, ticket_id: int) -> list[TicketHistory]:
    with fixture.db.session_factory() as session:
        return list(
            session.scalars(
                select(TicketHistory)
                .where(TicketHistory.ticket_id == ticket_id)
                .order_by(TicketHistory.id.asc())
            ).all()
        )


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]
    return body["error"]


def transition_cases():
    cases = []
    for current in STATUSES:
        for target in STATUSES:
            allowed = target == current or target in STATUS_TRANSITIONS[current]
            cases.append(
                pytest.param(
                    current,
                    target,
                    allowed,
                    id=f"{current.replace(' ', '-')}__{target.replace(' ', '-')}",
                )
            )
    return cases


@pytest.mark.parametrize(("current", "target", "allowed"), transition_cases())
def test_status_transition_matrix(
    update_client: TestClient,
    update_fixture: UpdateFixture,
    current: str,
    target: str,
    allowed: bool,
) -> None:
    ticket_id = make_ticket(update_fixture, status=current)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"status": target})

    if not allowed:
        assert_error(response, 409, "invalid_transition")
        values = ticket_values(update_fixture, ticket_id)
        assert values["status"] == current
        assert values["updated_at"] == BASE_TIME
        assert history_rows(update_fixture, ticket_id) == []
        return

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == target
    rows = history_rows(update_fixture, ticket_id)
    if target == current:
        assert rows == []
        assert parse_time(body["updated_at"]) == BASE_TIME
        return

    assert len(rows) == 1
    row = rows[0]
    assert row.field == "status"
    assert row.old_value == current
    assert row.new_value == target
    assert row.changed_by_id == update_fixture.agent_a
    assert row.changed_at.tzinfo == timezone.utc
    assert parse_time(body["updated_at"]) > BASE_TIME


def test_same_status_with_identical_values_is_a_noop(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(
        update_fixture,
        status="In Progress",
        priority="High",
        category="Billing",
        assignee_id=update_fixture.agent_a,
    )
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={
            "title": "Original title",
            "description": "Original description",
            "status": "In Progress",
            "priority": "High",
            "category": "Billing",
            "assignee_id": update_fixture.agent_a,
        },
    )

    assert response.status_code == 200
    assert parse_time(response.json()["updated_at"]) == BASE_TIME
    assert history_rows(update_fixture, ticket_id) == []


def test_same_status_with_title_change_writes_no_status_history(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, status="Open")
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "Open", "title": "Renamed ticket"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed ticket"
    assert response.json()["status"] == "Open"
    assert parse_time(response.json()["updated_at"]) > BASE_TIME
    assert history_rows(update_fixture, ticket_id) == []


def test_title_and_description_changes_update_timestamp_without_history(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={
            "title": "  Duplicate charge on order 42  ",
            "description": "  Updated description.\nSecond line.  ",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Duplicate charge on order 42"
    assert body["description"] == "Updated description.\nSecond line."
    assert parse_time(body["updated_at"]) > BASE_TIME
    assert history_rows(update_fixture, ticket_id) == []

    values = ticket_values(update_fixture, ticket_id)
    assert values["title"] == "Duplicate charge on order 42"
    assert values["description"] == "Updated description.\nSecond line."
    assert values["created_at"] == BASE_TIME


def test_closed_ticket_metadata_can_still_be_edited(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, status="Closed", priority="Low")
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={"title": "Closed but editable", "priority": "Urgent"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "Closed"
    assert body["priority"] == "Urgent"
    rows = history_rows(update_fixture, ticket_id)
    assert len(rows) == 1
    assert rows[0].field == "priority"
    assert rows[0].old_value == "Low"
    assert rows[0].new_value == "Urgent"


def test_multiple_tracked_changes_write_rows_in_one_transaction(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(
        update_fixture,
        status="Open",
        priority="Low",
        category="Billing",
        assignee_id=None,
    )
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={
            "status": "In Progress",
            "priority": "High",
            "category": "Technical",
            "assignee_id": update_fixture.agent_b,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "In Progress"
    assert body["priority"] == "High"
    assert body["category"] == "Technical"
    assert body["assignee"] == {"id": update_fixture.agent_b, "name": "Blake Agent"}

    rows = history_rows(update_fixture, ticket_id)
    assert [row.field for row in rows] == ["status", "priority", "category", "assignee"]
    assert [(row.old_value, row.new_value) for row in rows] == [
        ("Open", "In Progress"),
        ("Low", "High"),
        ("Billing", "Technical"),
        (None, "Blake Agent"),
    ]
    assert {row.changed_by_id for row in rows} == {update_fixture.agent_a}
    assert {row.changed_at for row in rows} == {rows[0].changed_at}
    assert rows[0].changed_at.tzinfo == timezone.utc
    assert ticket_values(update_fixture, ticket_id)["updated_at"] == rows[0].changed_at
    assert parse_time(body["updated_at"]) > BASE_TIME


def test_assigning_an_agent_stores_the_agent_name(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=None)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"assignee_id": update_fixture.agent_b}
    )

    assert response.status_code == 200
    assert response.json()["assignee"] == {
        "id": update_fixture.agent_b,
        "name": "Blake Agent",
    }
    rows = history_rows(update_fixture, ticket_id)
    assert len(rows) == 1
    assert rows[0].field == "assignee"
    assert rows[0].old_value is None
    assert rows[0].new_value == "Blake Agent"


def test_reassigning_stores_old_and_new_agent_names(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=update_fixture.agent_a)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"assignee_id": update_fixture.agent_b}
    )

    assert response.status_code == 200
    rows = history_rows(update_fixture, ticket_id)
    assert len(rows) == 1
    assert rows[0].old_value == "Avery Agent"
    assert rows[0].new_value == "Blake Agent"


def test_unassigning_an_agent_stores_null(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=update_fixture.agent_b)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"assignee_id": None})

    assert response.status_code == 200
    assert response.json()["assignee"] is None
    rows = history_rows(update_fixture, ticket_id)
    assert len(rows) == 1
    assert rows[0].field == "assignee"
    assert rows[0].old_value == "Blake Agent"
    assert rows[0].new_value is None


def test_omitting_assignee_does_not_unassign(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=update_fixture.agent_a)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"title": "New title"})

    assert response.status_code == 200
    assert response.json()["assignee"] == {"id": update_fixture.agent_a, "name": "Avery Agent"}
    assert history_rows(update_fixture, ticket_id) == []


def test_same_assignee_writes_no_history(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=update_fixture.agent_a)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"assignee_id": update_fixture.agent_a}
    )

    assert response.status_code == 200
    assert parse_time(response.json()["updated_at"]) == BASE_TIME
    assert history_rows(update_fixture, ticket_id) == []


def test_unassigning_an_unassigned_ticket_is_a_noop(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=None)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"assignee_id": None})

    assert response.status_code == 200
    assert response.json()["assignee"] is None
    assert parse_time(response.json()["updated_at"]) == BASE_TIME
    assert history_rows(update_fixture, ticket_id) == []


def test_invalid_transition_rolls_back_other_fields(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, status="Open", priority="Low", assignee_id=None)
    login_as(update_client, update_fixture.agent_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={
            "title": "Should not stick",
            "priority": "Urgent",
            "assignee_id": update_fixture.agent_b,
            "status": "Resolved",
        },
    )

    assert_error(response, 409, "invalid_transition")
    assert ticket_values(update_fixture, ticket_id) == before
    assert history_rows(update_fixture, ticket_id) == []


def test_invalid_assignee_rolls_back_other_fields(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, status="Open", priority="Low")
    login_as(update_client, update_fixture.agent_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={
            "title": "Should not stick",
            "priority": "Urgent",
            "status": "In Progress",
            "assignee_id": update_fixture.customer_a,
        },
    )

    error = assert_error(response, 422, "validation_error")
    assert "assignee_id" in error["fields"]
    assert ticket_values(update_fixture, ticket_id) == before
    assert history_rows(update_fixture, ticket_id) == []


def test_unknown_assignee_returns_422(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"assignee_id": 999_999}
    )

    assert_error(response, 422, "validation_error")
    assert history_rows(update_fixture, ticket_id) == []


def test_missing_ticket_returns_404(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    login_as(update_client, update_fixture.agent_a)
    response = update_client.patch("/api/tickets/999999", json={"title": "New title"})
    assert_error(response, 404, "not_found")


def test_customer_is_forbidden(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.customer_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"title": "Hacked"})

    assert_error(response, 403, "forbidden")
    assert ticket_values(update_fixture, ticket_id) == before


def test_customer_is_forbidden_even_for_a_missing_ticket(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    login_as(update_client, update_fixture.customer_a)
    response = update_client.patch("/api/tickets/999999", json={"title": "Hacked"})
    assert_error(response, 403, "forbidden")


def test_anonymous_is_unauthenticated(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    update_client.cookies.clear()

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={"title": "Nope"})

    assert_error(response, 401, "unauthenticated")


def test_empty_patch_returns_422(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={})

    assert_error(response, 422, "validation_error")
    assert ticket_values(update_fixture, ticket_id) == before


def test_unknown_field_returns_422_without_changes(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"title": "New title", "bogus": True}
    )

    assert_error(response, 422, "validation_error")
    assert ticket_values(update_fixture, ticket_id) == before


def test_customer_id_cannot_be_changed(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"customer_id": update_fixture.customer_b}
    )

    assert_error(response, 422, "validation_error")
    assert ticket_values(update_fixture, ticket_id)["customer_id"] == update_fixture.customer_a


@pytest.mark.parametrize("field", ["title", "description", "priority", "category", "status"])
def test_explicit_null_is_rejected_for_non_nullable_fields(
    update_client: TestClient, update_fixture: UpdateFixture, field: str
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={field: None})

    assert_error(response, 422, "validation_error")
    assert history_rows(update_fixture, ticket_id) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("priority", "Critical"),
        ("category", "Other"),
        ("status", "New"),
        ("status", "open"),
    ],
)
def test_invalid_enum_values_return_422(
    update_client: TestClient,
    update_fixture: UpdateFixture,
    field: str,
    value: str,
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json={field: value})

    assert_error(response, 422, "validation_error")
    assert history_rows(update_fixture, ticket_id) == []


@pytest.mark.parametrize("assignee_id", [0, -1, "2", 1.5, 2**63])
def test_invalid_assignee_id_values_return_422(
    update_client: TestClient, update_fixture: UpdateFixture, assignee_id
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"assignee_id": assignee_id}
    )

    assert_error(response, 422, "validation_error")
    assert history_rows(update_fixture, ticket_id) == []


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "   "},
        {"title": "x" * 201},
        {"description": "   "},
        {"description": "x" * 10_001},
    ],
)
def test_text_limits_return_422_without_changes(
    update_client: TestClient, update_fixture: UpdateFixture, payload: dict
) -> None:
    ticket_id = make_ticket(update_fixture)
    login_as(update_client, update_fixture.agent_a)
    before = ticket_values(update_fixture, ticket_id)

    response = update_client.patch(f"/api/tickets/{ticket_id}", json=payload)

    assert_error(response, 422, "validation_error")
    assert ticket_values(update_fixture, ticket_id) == before


def test_update_returns_full_ticket_detail(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, assignee_id=update_fixture.agent_a)
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}", json={"priority": "Urgent"}
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "id",
        "title",
        "description",
        "customer",
        "assignee",
        "created_by",
        "priority",
        "status",
        "category",
        "created_at",
        "updated_at",
    }
    assert body["id"] == ticket_id
    assert body["customer"] == {
        "id": update_fixture.customer_a,
        "name": "Casey Customer",
        "email": "customer1@example.com",
    }
    assert body["assignee"] == {"id": update_fixture.agent_a, "name": "Avery Agent"}
    assert body["created_by"] == {"id": update_fixture.agent_a, "name": "Avery Agent"}
    assert body["created_at"].endswith("Z")
    assert body["updated_at"].endswith("Z")
    assert "password" not in response.text.lower()


def test_history_records_actor_and_utc_time(
    update_client: TestClient, update_fixture: UpdateFixture
) -> None:
    ticket_id = make_ticket(update_fixture, status="Resolved", priority="Medium")
    login_as(update_client, update_fixture.agent_a)

    response = update_client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "In Progress", "priority": "Low"},
    )

    assert response.status_code == 200
    rows = history_rows(update_fixture, ticket_id)
    assert len(rows) == 2
    for row in rows:
        assert row.changed_by_id == update_fixture.agent_a
        assert row.changed_at.tzinfo == timezone.utc
        assert row.changed_at > BASE_TIME
        assert row.old_value != row.new_value
    assert [(row.field, row.old_value, row.new_value) for row in rows] == [
        ("status", "Resolved", "In Progress"),
        ("priority", "Medium", "Low"),
    ]
