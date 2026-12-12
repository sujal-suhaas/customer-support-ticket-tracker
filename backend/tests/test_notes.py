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
from app.models import Ticket, TicketHistory, TicketNote, User
from tests.data_helpers import TempDatabase, create_temp_database

BASE_TIME = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class NotesFixture:
    db: TempDatabase
    agent_a: int
    agent_b: int
    customer_a: int
    customer_b: int


@pytest.fixture(scope="module")
def notes_fixture(tmp_path_factory: pytest.TempPathFactory) -> NotesFixture:
    database = create_temp_database(tmp_path_factory.mktemp("ticket-notes"))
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

    fixture = NotesFixture(
        db=database,
        agent_a=ids[0],
        agent_b=ids[1],
        customer_a=ids[2],
        customer_b=ids[3],
    )
    yield fixture
    database.engine.dispose()


@pytest.fixture()
def notes_client(notes_fixture: NotesFixture):
    def override_db():
        with notes_fixture.db.session_factory() as session:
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
    fixture: NotesFixture,
    *,
    customer_id: int | None = None,
    created_at: datetime = BASE_TIME,
) -> int:
    with fixture.db.session_factory() as session:
        ticket = Ticket(
            title="Original title",
            description="Original description",
            customer_id=customer_id or fixture.customer_a,
            created_by_id=fixture.agent_a,
            priority="Medium",
            status="Open",
            category="General",
            created_at=created_at,
            updated_at=created_at,
        )
        session.add(ticket)
        session.commit()
        return ticket.id


def insert_note(
    fixture: NotesFixture,
    ticket_id: int,
    body: str,
    *,
    author_id: int | None = None,
    created_at: datetime = BASE_TIME,
) -> int:
    with fixture.db.session_factory() as session:
        note = TicketNote(
            ticket_id=ticket_id,
            author_id=author_id or fixture.agent_a,
            body=body,
            created_at=created_at,
        )
        session.add(note)
        session.commit()
        return note.id


def note_count(fixture: NotesFixture, ticket_id: int) -> int:
    with fixture.db.session_factory() as session:
        return session.scalar(
            select(func.count(TicketNote.id)).where(TicketNote.ticket_id == ticket_id)
        ) or 0


def ticket_values(fixture: NotesFixture, ticket_id: int) -> dict:
    with fixture.db.session_factory() as session:
        ticket = session.get(Ticket, ticket_id)
        assert ticket is not None
        return {
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
        }


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"]["code"] == code
    assert body["error"]["message"]
    return body["error"]


def test_list_notes_returns_oldest_first(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    later = insert_note(
        notes_fixture,
        ticket_id,
        "Third",
        created_at=BASE_TIME + timedelta(hours=2),
    )
    earlier = insert_note(
        notes_fixture,
        ticket_id,
        "First",
        created_at=BASE_TIME,
    )
    middle = insert_note(
        notes_fixture,
        ticket_id,
        "Second",
        created_at=BASE_TIME + timedelta(hours=1),
    )

    login_as(notes_client, notes_fixture.agent_a)
    response = notes_client.get(f"/api/tickets/{ticket_id}/notes")

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == [earlier, middle, later]
    assert [item["body"] for item in body["items"]] == ["First", "Second", "Third"]
    assert set(body) == {"items"}
    assert "password" not in response.text.lower()


def test_empty_notes_list(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_a)

    response = notes_client.get(f"/api/tickets/{ticket_id}/notes")

    assert response.status_code == 200
    assert response.json() == {"items": []}


def test_create_note_trims_body_and_returns_author_and_utc_time(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_a)

    response = notes_client.post(
        f"/api/tickets/{ticket_id}/notes",
        json={"body": "  Requested a screenshot.\nSecond line.  "},
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "body", "author", "created_at"}
    assert body["body"] == "Requested a screenshot.\nSecond line."
    assert body["author"] == {"id": notes_fixture.agent_a, "name": "Avery Agent"}
    assert body["created_at"].endswith("Z")
    assert parse_time(body["created_at"]).tzinfo == timezone.utc
    assert "password" not in response.text.lower()

    with notes_fixture.db.session_factory() as session:
        note = session.get(TicketNote, body["id"])
        assert note is not None
        assert note.ticket_id == ticket_id
        assert note.author_id == notes_fixture.agent_a
        assert note.body == "Requested a screenshot.\nSecond line."
        assert note.created_at.tzinfo == timezone.utc


def test_multiple_notes_are_listed_oldest_first(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_a)
    first = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "First note"}
    )
    login_as(notes_client, notes_fixture.agent_b)
    second = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Second note"}
    )

    assert first.status_code == 201
    assert second.status_code == 201
    login_as(notes_client, notes_fixture.agent_a)
    response = notes_client.get(f"/api/tickets/{ticket_id}/notes")

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["body"] for item in items] == ["First note", "Second note"]
    assert [item["author"]["id"] for item in items] == [
        notes_fixture.agent_a,
        notes_fixture.agent_b,
    ]
    assert [item["id"] for item in items] == [first.json()["id"], second.json()["id"]]


def test_create_note_does_not_change_ticket_updated_at_or_history(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    before = ticket_values(notes_fixture, ticket_id)
    login_as(notes_client, notes_fixture.agent_a)

    response = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Status unchanged"}
    )

    assert response.status_code == 201
    after = ticket_values(notes_fixture, ticket_id)
    assert after == before
    with notes_fixture.db.session_factory() as session:
        history_count = session.scalar(
            select(func.count(TicketHistory.id)).where(
                TicketHistory.ticket_id == ticket_id
            )
        )
    assert history_count == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"body": "   \n\t  "},
        {"body": "x" * 10_001},
        {"body": "Valid", "extra": True},
        {},
        {"body": None},
        {"body": 123},
        {"body": ["not", "text"]},
    ],
    ids=["whitespace", "too-long", "unknown-field", "missing", "null", "number", "list"],
)
def test_invalid_note_bodies_return_422_without_writing(
    notes_client: TestClient, notes_fixture: NotesFixture, payload: dict
) -> None:
    ticket_id = make_ticket(notes_fixture)
    before = note_count(notes_fixture, ticket_id)
    login_as(notes_client, notes_fixture.agent_a)

    response = notes_client.post(f"/api/tickets/{ticket_id}/notes", json=payload)

    assert_error(response, 422, "validation_error")
    assert note_count(notes_fixture, ticket_id) == before


def test_exact_maximum_body_length_is_accepted(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_a)
    body = "x" * 10_000

    response = notes_client.post(f"/api/tickets/{ticket_id}/notes", json={"body": body})

    assert response.status_code == 201
    assert response.json()["body"] == body
    assert len(response.json()["body"]) == 10_000


def test_note_author_is_the_current_agent(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_b)

    response = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Blake was here"}
    )

    assert response.status_code == 201
    assert response.json()["author"] == {"id": notes_fixture.agent_b, "name": "Blake Agent"}
    with notes_fixture.db.session_factory() as session:
        note = session.get(TicketNote, response.json()["id"])
        assert note is not None
        assert note.author_id == notes_fixture.agent_b


def test_notes_are_isolated_by_ticket(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    first_ticket = make_ticket(notes_fixture)
    second_ticket = make_ticket(notes_fixture)
    insert_note(notes_fixture, first_ticket, "Only on the first ticket")
    login_as(notes_client, notes_fixture.agent_a)

    response = notes_client.get(f"/api/tickets/{second_ticket}/notes")

    assert response.status_code == 200
    assert response.json() == {"items": []}


def test_customer_cannot_list_or_create_notes(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.customer_a)

    get_response = notes_client.get(f"/api/tickets/{ticket_id}/notes")
    post_response = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Customer note"}
    )
    missing_response = notes_client.get("/api/tickets/999999/notes")

    assert_error(get_response, 403, "forbidden")
    assert_error(post_response, 403, "forbidden")
    assert_error(missing_response, 403, "forbidden")
    assert note_count(notes_fixture, ticket_id) == 0


def test_anonymous_requests_return_401(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    notes_client.cookies.clear()

    get_response = notes_client.get(f"/api/tickets/{ticket_id}/notes")
    post_response = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Anonymous note"}
    )

    assert_error(get_response, 401, "unauthenticated")
    assert_error(post_response, 401, "unauthenticated")
    assert note_count(notes_fixture, ticket_id) == 0


def test_missing_ticket_returns_404_for_agent(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    login_as(notes_client, notes_fixture.agent_a)

    get_response = notes_client.get("/api/tickets/999999/notes")
    post_response = notes_client.post(
        "/api/tickets/999999/notes", json={"body": "Nowhere to go"}
    )

    assert_error(get_response, 404, "not_found")
    assert_error(post_response, 404, "not_found")


def test_note_endpoints_are_append_only(
    notes_client: TestClient, notes_fixture: NotesFixture
) -> None:
    ticket_id = make_ticket(notes_fixture)
    login_as(notes_client, notes_fixture.agent_a)
    created = notes_client.post(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Original note"}
    )
    assert created.status_code == 201

    patch_response = notes_client.patch(
        f"/api/tickets/{ticket_id}/notes", json={"body": "Edited note"}
    )
    delete_response = notes_client.delete(f"/api/tickets/{ticket_id}/notes")

    assert_error(patch_response, 405, "method_not_allowed")
    assert_error(delete_response, 405, "method_not_allowed")
    with notes_fixture.db.session_factory() as session:
        note = session.get(TicketNote, created.json()["id"])
        assert note is not None
        assert note.body == "Original note"
