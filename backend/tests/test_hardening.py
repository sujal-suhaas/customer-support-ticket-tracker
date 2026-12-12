from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.core.errors import AppError
from app.core.security import create_session_token
from app.db import get_db
from app.main import app
from app.models import Ticket, TicketHistory, User
from app.models.constants import MAX_PAGE
from app.schemas.tickets import TicketUpdateRequest
from app.services.tickets import TicketService
from tests.data_helpers import TempDatabase, create_temp_database

BASE_TIME = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class HardeningFixture:
    db: TempDatabase
    agent: int
    agent_b: int
    customer: int
    ticket_id: int


@pytest.fixture()
def hardening_fixture(tmp_path: Path) -> HardeningFixture:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        agent = User(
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
        customer = User(
            name="Émile Zola",
            email="emile@example.com",
            password_hash="x",
            role="customer",
        )
        session.add_all([agent, agent_b, customer])
        session.flush()
        ticket = Ticket(
            title="Café crash",
            description="Accented search coverage.",
            customer_id=customer.id,
            assignee_id=agent.id,
            created_by_id=agent.id,
            priority="High",
            status="In Progress",
            category="Technical",
            created_at=BASE_TIME,
            updated_at=BASE_TIME,
        )
        session.add(ticket)
        session.commit()
        fixture = HardeningFixture(
            db=database,
            agent=agent.id,
            agent_b=agent_b.id,
            customer=customer.id,
            ticket_id=ticket.id,
        )

    yield fixture
    database.engine.dispose()


@pytest.fixture()
def hardening_client(hardening_fixture: HardeningFixture):
    def override_db():
        with hardening_fixture.db.session_factory() as session:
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


@pytest.mark.parametrize("query", ["emile", "ÉMILE", "Émile Zola"])
def test_search_matches_accented_customer_name(
    hardening_client: TestClient, hardening_fixture: HardeningFixture, query: str
) -> None:
    login_as(hardening_client, hardening_fixture.agent)
    response = hardening_client.get("/api/tickets", params={"q": query})
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == hardening_fixture.ticket_id


@pytest.mark.parametrize("query", ["cafe", "CAFÉ"])
def test_search_matches_accented_ticket_title(
    hardening_client: TestClient, hardening_fixture: HardeningFixture, query: str
) -> None:
    login_as(hardening_client, hardening_fixture.agent)
    response = hardening_client.get("/api/tickets", params={"q": query})
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_huge_page_and_ticket_ids_return_validation_errors(
    hardening_client: TestClient, hardening_fixture: HardeningFixture
) -> None:
    login_as(hardening_client, hardening_fixture.agent)
    assert_error(
        hardening_client.get("/api/tickets", params={"page": 10**30}), 422, "validation_error"
    )
    assert_error(
        hardening_client.get("/api/tickets", params={"page": MAX_PAGE + 1}),
        422,
        "validation_error",
    )
    huge_id = 10**30
    assert_error(hardening_client.get(f"/api/tickets/{huge_id}"), 422, "validation_error")
    assert_error(
        hardening_client.get(f"/api/tickets/{huge_id}/notes"), 422, "validation_error"
    )
    assert_error(
        hardening_client.get(f"/api/tickets/{huge_id}/history"), 422, "validation_error"
    )


def test_large_but_bounded_page_returns_empty_results(
    hardening_client: TestClient, hardening_fixture: HardeningFixture
) -> None:
    login_as(hardening_client, hardening_fixture.agent)
    response = hardening_client.get("/api/tickets", params={"page": MAX_PAGE})
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_stale_status_write_is_rejected_after_another_writer_wins(
    hardening_fixture: HardeningFixture,
) -> None:
    session_factory = hardening_fixture.db.session_factory

    class RacingService(TicketService):
        def _validated_status(self, ticket, data, supplied):
            result = super()._validated_status(ticket, data, supplied)
            if result != ticket.status:
                with session_factory() as other:
                    other_ticket = other.get(Ticket, ticket.id)
                    assert other_ticket is not None
                    other_ticket.status = "Awaiting Customer"
                    other.commit()
            return result

    with session_factory() as session:
        agent = session.get(User, hardening_fixture.agent)
        assert agent is not None
        service = RacingService(session)
        with pytest.raises(AppError) as caught:
            service.update_ticket(
                agent,
                hardening_fixture.ticket_id,
                TicketUpdateRequest(status="Resolved"),
            )

    assert caught.value.status_code == 409
    assert caught.value.code == "invalid_transition"
    with session_factory() as session:
        ticket = session.get(Ticket, hardening_fixture.ticket_id)
        assert ticket is not None
        assert ticket.status == "Awaiting Customer"
        history = list(
            session.scalars(
                select(TicketHistory).where(
                    TicketHistory.ticket_id == hardening_fixture.ticket_id
                )
            ).all()
        )
        assert history == []


def test_partial_update_preserves_concurrent_fields(
    hardening_client: TestClient, hardening_fixture: HardeningFixture
) -> None:
    login_as(hardening_client, hardening_fixture.agent)
    first = hardening_client.patch(
        f"/api/tickets/{hardening_fixture.ticket_id}",
        json={"priority": "Urgent", "assignee_id": hardening_fixture.agent_b},
    )
    assert first.status_code == 200

    second = hardening_client.patch(
        f"/api/tickets/{hardening_fixture.ticket_id}",
        json={"title": "Café crash fixed"},
    )
    assert second.status_code == 200
    body = second.json()
    assert body["title"] == "Café crash fixed"
    assert body["priority"] == "Urgent"
    assert body["assignee"]["id"] == hardening_fixture.agent_b


def test_alembic_metadata_contains_every_model() -> None:
    import app.models  # noqa: F401
    from app.db import Base

    assert set(Base.metadata.tables) == {
        "users",
        "tickets",
        "ticket_notes",
        "ticket_history",
    }
