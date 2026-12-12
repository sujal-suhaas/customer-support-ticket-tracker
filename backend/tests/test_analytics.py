from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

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
class AnalyticsFixture:
    db: TempDatabase
    agent: int
    customer: int
    other_customer: int


@pytest.fixture()
def analytics_fixture(tmp_path: Path):
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        agent = User(
            name="Avery Agent",
            email="agent1@example.com",
            password_hash="x",
            role="agent",
        )
        customer = User(
            name="Casey Customer",
            email="customer1@example.com",
            password_hash="x",
            role="customer",
        )
        other_customer = User(
            name="Drew Customer",
            email="customer2@example.com",
            password_hash="x",
            role="customer",
        )
        session.add_all([agent, customer, other_customer])
        session.flush()
        ids = (agent.id, customer.id, other_customer.id)
        session.commit()

    fixture = AnalyticsFixture(
        db=database,
        agent=ids[0],
        customer=ids[1],
        other_customer=ids[2],
    )
    yield fixture
    database.engine.dispose()


@pytest.fixture()
def analytics_client(analytics_fixture: AnalyticsFixture):
    def override_db():
        with analytics_fixture.db.session_factory() as session:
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
    assert body["error"]["message"]


def make_ticket(
    fixture: AnalyticsFixture,
    *,
    status: str = "Open",
    category: str = "General",
    customer_id: int | None = None,
) -> int:
    with fixture.db.session_factory() as session:
        ticket = Ticket(
            title="Analytics ticket",
            description="Analytics description",
            customer_id=customer_id or fixture.customer,
            created_by_id=fixture.agent,
            priority="Medium",
            status=status,
            category=category,
            created_at=BASE_TIME,
            updated_at=BASE_TIME,
        )
        session.add(ticket)
        session.commit()
        return ticket.id


def snapshot(fixture: AnalyticsFixture) -> tuple:
    with fixture.db.session_factory() as session:
        tickets = [
            tuple(row)
            for row in session.execute(
                select(
                    Ticket.id,
                    Ticket.title,
                    Ticket.status,
                    Ticket.category,
                    Ticket.priority,
                    Ticket.assignee_id,
                    Ticket.created_at,
                    Ticket.updated_at,
                ).order_by(Ticket.id)
            ).all()
        ]
        counts = (
            session.scalar(select(func.count(Ticket.id))) or 0,
            session.scalar(select(func.count(TicketNote.id))) or 0,
            session.scalar(select(func.count(TicketHistory.id))) or 0,
        )
        return tickets, counts


def test_agent_receives_exact_zero_filled_shape(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    login_as(analytics_client, analytics_fixture.agent)

    response = analytics_client.get("/api/analytics")

    assert response.status_code == 200
    assert response.json() == {
        "total": 0,
        "by_status": [
            {"status": "Open", "count": 0},
            {"status": "In Progress", "count": 0},
            {"status": "Awaiting Customer", "count": 0},
            {"status": "Resolved", "count": 0},
            {"status": "Closed", "count": 0},
        ],
        "by_category": [
            {"category": "Billing", "count": 0},
            {"category": "Technical", "count": 0},
            {"category": "Account", "count": 0},
            {"category": "General", "count": 0},
        ],
    }


def test_counts_cover_all_tickets_across_customers(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    make_ticket(analytics_fixture, status="Open", category="Billing")
    make_ticket(
        analytics_fixture,
        status="Open",
        category="Billing",
        customer_id=analytics_fixture.other_customer,
    )
    make_ticket(analytics_fixture, status="In Progress", category="Technical")
    make_ticket(
        analytics_fixture,
        status="Awaiting Customer",
        category="Account",
        customer_id=analytics_fixture.other_customer,
    )
    make_ticket(analytics_fixture, status="Resolved", category="General")
    make_ticket(
        analytics_fixture,
        status="Closed",
        category="Billing",
        customer_id=analytics_fixture.other_customer,
    )
    login_as(analytics_client, analytics_fixture.agent)

    response = analytics_client.get("/api/analytics")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"total", "by_status", "by_category"}
    assert body["total"] == 6
    assert body["by_status"] == [
        {"status": "Open", "count": 2},
        {"status": "In Progress", "count": 1},
        {"status": "Awaiting Customer", "count": 1},
        {"status": "Resolved", "count": 1},
        {"status": "Closed", "count": 1},
    ]
    assert body["by_category"] == [
        {"category": "Billing", "count": 3},
        {"category": "Technical", "count": 1},
        {"category": "Account", "count": 1},
        {"category": "General", "count": 1},
    ]


def test_status_updates_are_reflected_in_counts(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    first = make_ticket(analytics_fixture, status="Open", category="Billing")
    second = make_ticket(analytics_fixture, status="Open", category="Billing")
    login_as(analytics_client, analytics_fixture.agent)

    first_update = analytics_client.patch(
        f"/api/tickets/{first}", json={"status": "In Progress"}
    )
    second_update = analytics_client.patch(
        f"/api/tickets/{second}", json={"status": "In Progress"}
    )
    final_update = analytics_client.patch(
        f"/api/tickets/{second}", json={"status": "Resolved"}
    )

    assert first_update.status_code == 200
    assert second_update.status_code == 200
    assert final_update.status_code == 200

    response = analytics_client.get("/api/analytics")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert body["by_status"] == [
        {"status": "Open", "count": 0},
        {"status": "In Progress", "count": 1},
        {"status": "Awaiting Customer", "count": 0},
        {"status": "Resolved", "count": 1},
        {"status": "Closed", "count": 0},
    ]
    assert body["by_category"] == [
        {"category": "Billing", "count": 2},
        {"category": "Technical", "count": 0},
        {"category": "Account", "count": 0},
        {"category": "General", "count": 0},
    ]


def test_anonymous_request_returns_401(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    make_ticket(analytics_fixture)
    analytics_client.cookies.clear()

    response = analytics_client.get("/api/analytics")

    assert_error(response, 401, "unauthenticated")


def test_customer_request_returns_403(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    make_ticket(analytics_fixture)
    login_as(analytics_client, analytics_fixture.customer)

    response = analytics_client.get("/api/analytics")

    assert_error(response, 403, "forbidden")


def test_agent_request_returns_200(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    make_ticket(analytics_fixture, status="Closed", category="Account")
    login_as(analytics_client, analytics_fixture.agent)

    response = analytics_client.get("/api/analytics")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["by_status"][4] == {"status": "Closed", "count": 1}
    assert response.json()["by_category"][2] == {"category": "Account", "count": 1}


def test_post_returns_method_not_allowed(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    login_as(analytics_client, analytics_fixture.agent)

    response = analytics_client.post("/api/analytics", json={})

    assert_error(response, 405, "method_not_allowed")


def test_analytics_reads_do_not_mutate(
    analytics_client: TestClient, analytics_fixture: AnalyticsFixture
) -> None:
    changed = make_ticket(analytics_fixture, status="Open", category="Technical")
    make_ticket(analytics_fixture, status="Closed", category="General")
    login_as(analytics_client, analytics_fixture.agent)
    update = analytics_client.patch(
        f"/api/tickets/{changed}", json={"status": "In Progress"}
    )
    assert update.status_code == 200
    before = snapshot(analytics_fixture)

    first = analytics_client.get("/api/analytics")
    second = analytics_client.get("/api/analytics")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert snapshot(analytics_fixture) == before
