from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import settings
from app.core.security import create_session_token
from app.db import get_db
from app.main import app
from app.models import Ticket, TicketHistory, User
from tests.data_helpers import TempDatabase, create_temp_database

BASE_TIME = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class HistoryFixture:
    db: TempDatabase
    agent_a: int
    agent_b: int
    customer_a: int
    customer_b: int


@pytest.fixture(scope="module")
def history_fixture(tmp_path_factory: pytest.TempPathFactory) -> HistoryFixture:
    database = create_temp_database(tmp_path_factory.mktemp("ticket-history"))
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

    fixture = HistoryFixture(
        db=database,
        agent_a=ids[0],
        agent_b=ids[1],
        customer_a=ids[2],
        customer_b=ids[3],
    )
    yield fixture
    database.engine.dispose()


@pytest.fixture()
def history_client(history_fixture: HistoryFixture):
    def override_db():
        with history_fixture.db.session_factory() as session:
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
    fixture: HistoryFixture,
    *,
    customer_id: int | None = None,
    priority: str = "Medium",
    category: str = "General",
    status: str = "Open",
) -> int:
    with fixture.db.session_factory() as session:
        ticket = Ticket(
            title="History ticket",
            description="History description",
            customer_id=customer_id or fixture.customer_a,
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


def insert_history(
    fixture: HistoryFixture,
    ticket_id: int,
    *,
    field: str = "status",
    old_value: str | None = "Open",
    new_value: str | None = "In Progress",
    changed_by_id: int | None = None,
    changed_at: datetime = BASE_TIME,
) -> int:
    with fixture.db.session_factory() as session:
        entry = TicketHistory(
            ticket_id=ticket_id,
            changed_by_id=changed_by_id or fixture.agent_a,
            field=field,
            old_value=old_value,
            new_value=new_value,
            changed_at=changed_at,
        )
        session.add(entry)
        session.commit()
        return entry.id


def history_count(fixture: HistoryFixture, ticket_id: int) -> int:
    with fixture.db.session_factory() as session:
        return session.scalar(
            select(func.count(TicketHistory.id)).where(
                TicketHistory.ticket_id == ticket_id
            )
        ) or 0


def history_rows(fixture: HistoryFixture, ticket_id: int) -> list[tuple]:
    with fixture.db.session_factory() as session:
        statement = (
            select(
                TicketHistory.id,
                TicketHistory.ticket_id,
                TicketHistory.changed_by_id,
                TicketHistory.field,
                TicketHistory.old_value,
                TicketHistory.new_value,
                TicketHistory.changed_at,
            )
            .where(TicketHistory.ticket_id == ticket_id)
            .order_by(TicketHistory.id.asc())
        )
        return [tuple(row) for row in session.execute(statement).all()]


def ticket_snapshot(fixture: HistoryFixture, ticket_id: int) -> tuple:
    with fixture.db.session_factory() as session:
        ticket = session.get(Ticket, ticket_id)
        assert ticket is not None
        return (
            ticket.title,
            ticket.description,
            ticket.status,
            ticket.priority,
            ticket.category,
            ticket.assignee_id,
            ticket.created_at,
            ticket.updated_at,
        )


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]
    return body["error"]


def test_history_is_returned_oldest_first_with_id_tiebreak(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    latest_id = insert_history(
        history_fixture,
        ticket_id,
        field="priority",
        old_value="Low",
        new_value="Urgent",
        changed_at=BASE_TIME + timedelta(hours=2),
    )
    first_id = insert_history(
        history_fixture,
        ticket_id,
        field="status",
        old_value="Open",
        new_value="In Progress",
        changed_at=BASE_TIME,
    )
    tie_first_id = insert_history(
        history_fixture,
        ticket_id,
        field="category",
        old_value="General",
        new_value="Billing",
        changed_at=BASE_TIME + timedelta(hours=1),
    )
    tie_second_id = insert_history(
        history_fixture,
        ticket_id,
        field="assignee",
        old_value=None,
        new_value="Blake Agent",
        changed_at=BASE_TIME + timedelta(hours=1),
    )
    login_as(history_client, history_fixture.agent_b)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [
        first_id,
        tie_first_id,
        tie_second_id,
        latest_id,
    ]


def test_entry_shape_and_values_match_api_contract(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    entry_id = insert_history(
        history_fixture,
        ticket_id,
        field="status",
        old_value="Open",
        new_value="In Progress",
        changed_by_id=history_fixture.agent_a,
        changed_at=BASE_TIME,
    )
    login_as(history_client, history_fixture.agent_b)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "id": entry_id,
                "field": "status",
                "old_value": "Open",
                "new_value": "In Progress",
                "changed_by": {
                    "id": history_fixture.agent_a,
                    "name": "Avery Agent",
                },
                "changed_at": "2026-01-01T09:00:00Z",
            }
        ]
    }


@pytest.mark.parametrize(
    ("field", "old_value", "new_value"),
    [
        ("status", "Open", "In Progress"),
        ("priority", "High", "Urgent"),
        ("category", "Billing", "Technical"),
        ("assignee", None, "Blake Agent"),
        ("assignee", "Blake Agent", None),
    ],
)
def test_tracked_field_values_are_human_readable(
    history_client: TestClient,
    history_fixture: HistoryFixture,
    field: str,
    old_value: str | None,
    new_value: str | None,
) -> None:
    ticket_id = make_ticket(history_fixture)
    insert_history(
        history_fixture,
        ticket_id,
        field=field,
        old_value=old_value,
        new_value=new_value,
    )
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["field"] == field
    assert item["old_value"] == old_value
    assert item["new_value"] == new_value


def test_changed_by_is_the_recorded_actor(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    insert_history(
        history_fixture,
        ticket_id,
        field="priority",
        old_value="Low",
        new_value="Medium",
        changed_by_id=history_fixture.agent_a,
        changed_at=BASE_TIME,
    )
    insert_history(
        history_fixture,
        ticket_id,
        field="priority",
        old_value="Medium",
        new_value="High",
        changed_by_id=history_fixture.agent_b,
        changed_at=BASE_TIME + timedelta(minutes=1),
    )
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    assert [
        (item["changed_by"]["id"], item["changed_by"]["name"])
        for item in response.json()["items"]
    ] == [
        (history_fixture.agent_a, "Avery Agent"),
        (history_fixture.agent_b, "Blake Agent"),
    ]


def test_empty_history_returns_empty_list(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    assert response.json() == {"items": []}


def test_all_entries_are_returned_without_pagination(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    for index in range(12):
        insert_history(
            history_fixture,
            ticket_id,
            field="status",
            old_value=f"Old {index}",
            new_value=f"New {index}",
            changed_at=BASE_TIME + timedelta(minutes=index),
        )
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 12
    assert [item["old_value"] for item in items] == [
        f"Old {index}" for index in range(12)
    ]


def test_history_is_isolated_by_ticket(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    first_ticket = make_ticket(history_fixture)
    second_ticket = make_ticket(history_fixture)
    insert_history(history_fixture, first_ticket, old_value="First old")
    insert_history(history_fixture, second_ticket, old_value="Second old")
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{second_ticket}/history")

    assert response.status_code == 200
    assert [item["old_value"] for item in response.json()["items"]] == [
        "Second old"
    ]


def test_history_reflects_changes_written_by_ticket_update(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(
        history_fixture, priority="Low", category="General", status="Open"
    )
    login_as(history_client, history_fixture.agent_a)

    update = history_client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "In Progress", "priority": "High"},
    )
    assert update.status_code == 200

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert response.status_code == 200
    items = response.json()["items"]
    assert [
        (item["field"], item["old_value"], item["new_value"]) for item in items
    ] == [
        ("status", "Open", "In Progress"),
        ("priority", "Low", "High"),
    ]
    assert all(
        item["changed_by"]
        == {"id": history_fixture.agent_a, "name": "Avery Agent"}
        for item in items
    )
    assert [item["changed_at"] for item in items] == [
        update.json()["updated_at"]
    ] * 2
    assert [parse_time(item["changed_at"]).tzinfo for item in items] == [
        timezone.utc,
        timezone.utc,
    ]


def test_customer_cannot_read_history(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    own_ticket = make_ticket(
        history_fixture, customer_id=history_fixture.customer_a
    )
    insert_history(history_fixture, own_ticket)
    foreign_ticket = make_ticket(
        history_fixture, customer_id=history_fixture.customer_b
    )
    insert_history(history_fixture, foreign_ticket)
    login_as(history_client, history_fixture.customer_a)

    own_response = history_client.get(f"/api/tickets/{own_ticket}/history")
    foreign_response = history_client.get(
        f"/api/tickets/{foreign_ticket}/history"
    )
    missing_response = history_client.get("/api/tickets/999999/history")

    assert_error(own_response, 403, "forbidden")
    assert_error(foreign_response, 403, "forbidden")
    assert_error(missing_response, 403, "forbidden")


def test_anonymous_requests_return_401(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    insert_history(history_fixture, ticket_id)
    history_client.cookies.clear()

    ticket_response = history_client.get(f"/api/tickets/{ticket_id}/history")
    missing_response = history_client.get("/api/tickets/999999/history")

    assert_error(ticket_response, 401, "unauthenticated")
    assert_error(missing_response, 401, "unauthenticated")


def test_missing_ticket_returns_404_for_agent(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get("/api/tickets/999999/history")

    assert_error(response, 404, "not_found")


@pytest.mark.parametrize("ticket_id", [0, -1])
def test_invalid_ticket_ids_return_validation_error(
    history_client: TestClient, history_fixture: HistoryFixture, ticket_id: int
) -> None:
    login_as(history_client, history_fixture.agent_a)

    response = history_client.get(f"/api/tickets/{ticket_id}/history")

    assert_error(response, 422, "validation_error")


def test_history_reads_do_not_write_or_mutate(
    history_client: TestClient, history_fixture: HistoryFixture
) -> None:
    ticket_id = make_ticket(history_fixture)
    insert_history(history_fixture, ticket_id, old_value="Open")
    insert_history(
        history_fixture,
        ticket_id,
        field="priority",
        old_value="Medium",
        new_value="High",
        changed_at=BASE_TIME + timedelta(minutes=5),
    )
    login_as(history_client, history_fixture.agent_a)
    before_ticket = ticket_snapshot(history_fixture, ticket_id)
    before_history = history_rows(history_fixture, ticket_id)
    before_count = history_count(history_fixture, ticket_id)

    first = history_client.get(f"/api/tickets/{ticket_id}/history")
    second = history_client.get(f"/api/tickets/{ticket_id}/history")
    post_response = history_client.post(
        f"/api/tickets/{ticket_id}/history", json={}
    )

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert_error(post_response, 405, "method_not_allowed")
    assert ticket_snapshot(history_fixture, ticket_id) == before_ticket
    assert history_rows(history_fixture, ticket_id) == before_history
    assert history_count(history_fixture, ticket_id) == before_count