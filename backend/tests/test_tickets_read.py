from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.config import settings
from app.core.security import create_session_token
from app.db import get_db
from app.main import app
from app.models import Ticket, User
from tests.data_helpers import TempDatabase, create_temp_database

BASE_TIME = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class ReadFixture:
    db: TempDatabase
    agent_a: int
    agent_b: int
    customer_a: int
    customer_b: int
    tickets: dict[str, int]


@pytest.fixture(scope="module")
def read_fixture(tmp_path_factory: pytest.TempPathFactory) -> ReadFixture:
    database = create_temp_database(tmp_path_factory.mktemp("ticket-read"))
    with database.session_factory() as session:
        agent_b = User(
            name="Blake Agent", email="agent2@example.com", password_hash="x", role="agent"
        )
        agent_a = User(
            name="Avery Agent", email="agent1@example.com", password_hash="x", role="agent"
        )
        customer_a = User(
            name="Casey Customer", email="customer1@example.com", password_hash="x", role="customer"
        )
        customer_b = User(
            name="Drew Customer", email="customer2@example.com", password_hash="x", role="customer"
        )
        session.add_all([agent_b, agent_a, customer_a, customer_b])
        session.flush()

        specs = [
            ("duplicate", customer_a, "Duplicate charge", "High", "Open", "Billing", agent_a, 1),
            ("login", customer_a, "Login problem", "Low", "In Progress", "Technical", agent_b, 2),
            ("refund", customer_a, "Refund request", "Medium", "Awaiting Customer", "Account", None, 3),
            ("invoice", customer_a, "Invoice copy", "Urgent", "Resolved", "Billing", agent_a, 4),
            ("password", customer_a, "Password reset", "Low", "Closed", "Account", None, 5),
            ("dashboard", customer_a, "Slow dashboard", "High", "Open", "Technical", agent_a, 6),
            ("address", customer_a, "Update address", "Medium", "In Progress", "General", agent_b, 7),
            ("card", customer_b, "Card declined", "Urgent", "Open", "Billing", agent_a, 8),
            ("api", customer_b, "API error", "High", "In Progress", "Technical", agent_b, 9),
            ("email", customer_b, "Wrong email", "Low", "Awaiting Customer", "Account", None, 10),
            ("feature", customer_b, "Feature question", "Medium", "Resolved", "General", agent_a, 11),
            ("mismatch", customer_b, "Billing mismatch", "Urgent", "Closed", "Billing", None, 12),
            ("percent", customer_a, "Progress 50% done", "High", "Open", "Billing", agent_a, 13),
            ("underscore", customer_b, "alpha_beta issue", "Low", "Open", "Technical", agent_b, 13),
            ("lookalike", customer_a, "alphaXbeta issue", "High", "Open", "General", agent_a, 14),
        ]

        tickets: dict[str, int] = {}
        for key, customer, title, priority, status, category, assignee, day_offset in specs:
            created_at = BASE_TIME + timedelta(days=day_offset)
            ticket = Ticket(
                title=title,
                description=f"Description for {title}.",
                customer_id=customer.id,
                assignee_id=assignee.id if assignee is not None else None,
                created_by_id=agent_a.id,
                priority=priority,
                status=status,
                category=category,
                created_at=created_at,
                updated_at=created_at,
            )
            session.add(ticket)
            session.flush()
            tickets[key] = ticket.id

        session.commit()
        fixture = ReadFixture(
            db=database,
            agent_a=agent_a.id,
            agent_b=agent_b.id,
            customer_a=customer_a.id,
            customer_b=customer_b.id,
            tickets=tickets,
        )

    yield fixture
    database.engine.dispose()


@pytest.fixture()
def read_client(read_fixture: ReadFixture):
    def override_db():
        with read_fixture.db.session_factory() as session:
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


def assert_error(response, status_code: int, code: str) -> None:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"]["code"] == code
    assert "message" in body["error"]


def test_unauthenticated_requests_return_401(read_client: TestClient) -> None:
    for path in ("/api/tickets", "/api/tickets/1", "/api/agents"):
        assert_error(read_client.get(path), 401, "unauthenticated")


def test_agent_lists_all_tickets_newest_first(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    response = read_client.get("/api/tickets")

    assert response.status_code == 200
    body = response.json()
    assert (body["total"], body["page"], body["page_size"]) == (15, 1, 10)
    ids = [item["id"] for item in body["items"]]
    expected = [
        read_fixture.tickets["lookalike"],
        read_fixture.tickets["underscore"],
        read_fixture.tickets["percent"],
        read_fixture.tickets["mismatch"],
        read_fixture.tickets["feature"],
        read_fixture.tickets["email"],
        read_fixture.tickets["api"],
        read_fixture.tickets["card"],
        read_fixture.tickets["address"],
        read_fixture.tickets["dashboard"],
    ]
    assert ids == expected
    assert ids[1] > ids[2]

    first = body["items"][0]
    assert set(first) == {
        "id",
        "title",
        "customer",
        "assignee",
        "priority",
        "status",
        "category",
        "created_at",
        "updated_at",
    }
    assert first["customer"] == {
        "id": read_fixture.customer_a,
        "name": "Casey Customer",
        "email": "customer1@example.com",
    }
    assert first["assignee"] == {"id": read_fixture.agent_a, "name": "Avery Agent"}
    assert first["created_at"].endswith("Z")
    assert first["updated_at"].endswith("Z")
    assert "password" not in response.text.lower()


def test_customer_scope_survives_every_filter(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.customer_a)

    all_own = read_client.get("/api/tickets", params={"page_size": 100})
    assert all_own.status_code == 200
    body = all_own.json()
    assert body["total"] == 9
    assert len(body["items"]) == 9
    assert {item["customer"]["id"] for item in body["items"]} == {read_fixture.customer_a}

    open_own = read_client.get("/api/tickets", params={"status": "Open", "page_size": 100})
    assert open_own.json()["total"] == 4

    assigned_own = read_client.get(
        "/api/tickets", params={"assignee": str(read_fixture.agent_a), "page_size": 100}
    )
    assert assigned_own.json()["total"] == 5

    foreign_search = read_client.get(
        "/api/tickets", params={"q": "customer2@example.com", "page_size": 100}
    )
    assert foreign_search.json()["total"] == 0

    by_own_name = read_client.get("/api/tickets", params={"q": "casey", "page_size": 100})
    assert by_own_name.json()["total"] == 9


def test_search_matches_title_customer_name_and_email(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    by_title = read_client.get("/api/tickets", params={"q": "DUPLICATE"})
    assert by_title.json()["total"] == 1
    assert by_title.json()["items"][0]["id"] == read_fixture.tickets["duplicate"]

    by_name = read_client.get("/api/tickets", params={"q": "CaSeY"})
    assert by_name.json()["total"] == 9

    by_email = read_client.get("/api/tickets", params={"q": "CUSTOMER2@EXAMPLE.COM"})
    assert by_email.json()["total"] == 6

    blank = read_client.get("/api/tickets", params={"q": "   "})
    assert blank.json()["total"] == 15


def test_search_escapes_like_wildcards(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    percent = read_client.get("/api/tickets", params={"q": "50%"})
    assert percent.json()["total"] == 1
    assert percent.json()["items"][0]["id"] == read_fixture.tickets["percent"]

    underscore = read_client.get("/api/tickets", params={"q": "alpha_beta"})
    assert underscore.json()["total"] == 1
    assert underscore.json()["items"][0]["id"] == read_fixture.tickets["underscore"]

    lookalike = read_client.get("/api/tickets", params={"q": "alphaXbeta"})
    assert lookalike.json()["total"] == 1
    assert lookalike.json()["items"][0]["id"] == read_fixture.tickets["lookalike"]

    backslash = read_client.get("/api/tickets", params={"q": "\\"})
    assert backslash.status_code == 200
    assert backslash.json()["total"] == 0


def test_filters_combine_with_and(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    assert read_client.get("/api/tickets", params={"status": "Open"}).json()["total"] == 6
    assert read_client.get("/api/tickets", params={"priority": "High"}).json()["total"] == 5
    assert read_client.get("/api/tickets", params={"category": "Billing"}).json()["total"] == 5
    assert (
        read_client.get("/api/tickets", params={"assignee": str(read_fixture.agent_b)}).json()["total"]
        == 4
    )

    unassigned = read_client.get("/api/tickets", params={"assignee": "unassigned", "page_size": 100})
    assert unassigned.json()["total"] == 4
    assert all(item["assignee"] is None for item in unassigned.json()["items"])

    combined = read_client.get(
        "/api/tickets",
        params={"status": "Open", "priority": "High", "category": "Billing"},
    )
    assert combined.json()["total"] == 2
    assert {item["id"] for item in combined.json()["items"]} == {
        read_fixture.tickets["duplicate"],
        read_fixture.tickets["percent"],
    }

    search_and_filter = read_client.get("/api/tickets", params={"q": "alpha", "status": "Open"})
    assert search_and_filter.json()["total"] == 2

    escaped_search_and_filter = read_client.get(
        "/api/tickets", params={"q": "alpha_beta", "status": "Open"}
    )
    assert escaped_search_and_filter.json()["total"] == 1


def test_pagination_totals_and_pages_beyond_end(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    second_page = read_client.get("/api/tickets", params={"page": 2})
    assert second_page.status_code == 200
    assert second_page.json()["total"] == 15
    assert second_page.json()["page"] == 2
    assert len(second_page.json()["items"]) == 5

    beyond = read_client.get("/api/tickets", params={"page": 99})
    assert beyond.status_code == 200
    assert beyond.json() == {"items": [], "total": 15, "page": 99, "page_size": 10}

    max_size = read_client.get("/api/tickets", params={"page_size": 100})
    assert max_size.json()["total"] == 15
    assert len(max_size.json()["items"]) == 15

    last_oldest = read_client.get("/api/tickets", params={"page": 15, "page_size": 1})
    assert last_oldest.json()["items"][0]["id"] == read_fixture.tickets["duplicate"]

    empty_after_last = read_client.get("/api/tickets", params={"page": 16, "page_size": 1})
    assert empty_after_last.json()["items"] == []
    assert empty_after_last.json()["total"] == 15


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"status": "open"}, "status"),
        ({"priority": "urgent"}, "priority"),
        ({"category": "billing"}, "category"),
        ({"assignee": "abc"}, "assignee"),
        ({"assignee": "0"}, "assignee"),
        ({"assignee": "-1"}, "assignee"),
        ({"page": "0"}, "page"),
        ({"page": "-2"}, "page"),
        ({"page": "abc"}, "page"),
        ({"page_size": "0"}, "page_size"),
        ({"page_size": "101"}, "page_size"),
        ({"page_size": "abc"}, "page_size"),
        ({"q": "x" * 201}, "q"),
    ],
)
def test_invalid_query_parameters_return_422_envelope(
    read_client: TestClient, read_fixture: ReadFixture, params: dict[str, str], field: str
) -> None:
    login_as(read_client, read_fixture.agent_a)

    response = read_client.get("/api/tickets", params=params)

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["fields"]


def test_q_max_length_boundary_is_allowed(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    response = read_client.get("/api/tickets", params={"q": "x" * 200})

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_assignee_filter_requires_an_existing_agent(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    for value in (str(read_fixture.customer_a), "999999"):
        response = read_client.get("/api/tickets", params={"assignee": value})
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"
        assert "assignee" in response.json()["error"]["fields"]


def test_ticket_detail_shape_and_permissions(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    response = read_client.get(f"/api/tickets/{read_fixture.tickets['card']}")
    assert response.status_code == 200
    body = response.json()
    assert body["customer"] == {
        "id": read_fixture.customer_b,
        "name": "Drew Customer",
        "email": "customer2@example.com",
    }
    assert body["assignee"] == {"id": read_fixture.agent_a, "name": "Avery Agent"}
    assert body["created_by"] == {"id": read_fixture.agent_a, "name": "Avery Agent"}
    assert body["description"] == "Description for Card declined."
    assert body["created_at"].endswith("Z")
    assert "notes" not in body
    assert "history" not in body
    assert "password" not in response.text.lower()

    unassigned = read_client.get(f"/api/tickets/{read_fixture.tickets['refund']}")
    assert unassigned.status_code == 200
    assert unassigned.json()["assignee"] is None

    login_as(read_client, read_fixture.customer_a)
    own = read_client.get(f"/api/tickets/{read_fixture.tickets['duplicate']}")
    assert own.status_code == 200

    foreign = read_client.get(f"/api/tickets/{read_fixture.tickets['card']}")
    assert_error(foreign, 404, "not_found")
    assert foreign.json()["error"]["message"] == "Ticket not found"

    missing = read_client.get("/api/tickets/999999")
    assert_error(missing, 404, "not_found")
    assert missing.json() == foreign.json()


def test_ticket_id_validation(read_client: TestClient, read_fixture: ReadFixture) -> None:
    login_as(read_client, read_fixture.agent_a)

    for ticket_id in ("0", "-1", "abc"):
        response = read_client.get(f"/api/tickets/{ticket_id}")
        assert_error(response, 422, "validation_error")
        assert "ticket_id" in response.json()["error"]["fields"]


def test_agents_endpoint_is_agent_only_and_sorted_by_name(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    login_as(read_client, read_fixture.agent_a)

    response = read_client.get("/api/agents")
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"id": read_fixture.agent_a, "name": "Avery Agent"},
            {"id": read_fixture.agent_b, "name": "Blake Agent"},
        ]
    }

    login_as(read_client, read_fixture.customer_a)
    assert_error(read_client.get("/api/agents"), 403, "forbidden")


def test_list_queries_are_eager_loaded(
    read_client: TestClient, read_fixture: ReadFixture
) -> None:
    selects: list[str] = []

    def record_selects(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            selects.append(statement)

    event.listen(read_fixture.db.engine, "before_cursor_execute", record_selects)
    try:
        login_as(read_client, read_fixture.agent_a)
        response = read_client.get("/api/tickets", params={"page_size": 10})
    finally:
        event.remove(read_fixture.db.engine, "before_cursor_execute", record_selects)

    assert response.status_code == 200
    assert len(selects) == 3
