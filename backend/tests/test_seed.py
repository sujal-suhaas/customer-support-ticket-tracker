from __future__ import annotations

from collections import Counter

from sqlalchemy import func, select

from app.core.security import verify_password
from app.models import Ticket, TicketHistory, TicketNote, User
from app.models.constants import CATEGORY_VALUES, STATUS_TRANSITIONS, STATUS_VALUES
from app.services.seed import DEMO_PASSWORD, SeedService
from tests.data_helpers import create_temp_database


def test_seed_matches_required_counts_and_distribution(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        assert SeedService(session).seed_if_empty() is True

    with database.session_factory() as session:
        users = session.scalars(select(User).order_by(User.email)).all()
        assert len(users) == 5
        assert {user.email for user in users} == {
            "agent1@example.com",
            "agent2@example.com",
            "customer1@example.com",
            "customer2@example.com",
            "customer3@example.com",
        }
        assert Counter(user.role for user in users) == {"agent": 2, "customer": 3}
        assert all(verify_password(user.password_hash, DEMO_PASSWORD) for user in users)

        tickets = session.scalars(select(Ticket)).all()
        assert len(tickets) == 30
        assert Counter(ticket.status for ticket in tickets) == {
            "Open": 6,
            "In Progress": 6,
            "Awaiting Customer": 6,
            "Resolved": 6,
            "Closed": 6,
        }
        assert Counter(ticket.priority for ticket in tickets) == {
            "Low": 8,
            "Medium": 8,
            "High": 7,
            "Urgent": 7,
        }
        assert Counter(ticket.category for ticket in tickets) == {
            "Billing": 8,
            "Technical": 8,
            "Account": 7,
            "General": 7,
        }
        assert all(ticket.status in STATUS_VALUES for ticket in tickets)
        assert all(ticket.category in CATEGORY_VALUES for ticket in tickets)
        assert Counter(ticket.customer_id for ticket in tickets) == {
            customer.id: 10 for customer in users if customer.role == "customer"
        }

        unassigned = [ticket for ticket in tickets if ticket.assignee_id is None]
        assert len(unassigned) == 4
        assert len({ticket.status for ticket in unassigned}) == 4
        assert all(
            ticket.assignee.role == "agent" for ticket in tickets if ticket.assignee_id is not None
        )
        assert all(ticket.created_by.role == "agent" for ticket in tickets)

        notes = session.scalars(select(TicketNote)).all()
        assert len(notes) == 6
        assert len({note.ticket_id for note in notes}) >= 4
        assert all(note.author.role == "agent" for note in notes)


def test_seed_is_idempotent(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        assert SeedService(session).seed_if_empty() is True

    def counts(session) -> tuple[int, int, int, int]:
        return (
            session.scalar(select(func.count(User.id))),
            session.scalar(select(func.count(Ticket.id))),
            session.scalar(select(func.count(TicketNote.id))),
            session.scalar(select(func.count(TicketHistory.id))),
        )

    with database.session_factory() as session:
        before = counts(session)

    with database.session_factory() as session:
        assert SeedService(session).seed_if_empty() is False

    with database.session_factory() as session:
        assert counts(session) == before


def test_seeded_history_follows_transition_matrix(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        SeedService(session).seed_if_empty()

    with database.session_factory() as session:
        tickets = session.scalars(select(Ticket).order_by(Ticket.id)).all()
        histories = session.scalars(
            select(TicketHistory).order_by(
                TicketHistory.ticket_id, TicketHistory.changed_at, TicketHistory.id
            )
        ).all()
        by_ticket: dict[int, list[TicketHistory]] = {}
        for entry in histories:
            by_ticket.setdefault(entry.ticket_id, []).append(entry)

        for ticket in tickets:
            entries = by_ticket.get(ticket.id, [])
            assert ticket.updated_at >= ticket.created_at
            assert all(entry.changed_at >= ticket.created_at for entry in entries)
            assert all(entry.changed_at <= ticket.updated_at for entry in entries)
            if entries:
                assert ticket.updated_at == max(entry.changed_at for entry in entries)

            status_entries = [entry for entry in entries if entry.field == "status"]
            if ticket.status == "Open":
                assert status_entries == []
                continue

            current = "Open"
            for entry in status_entries:
                assert entry.old_value == current
                assert entry.new_value in STATUS_TRANSITIONS[current]
                current = entry.new_value
            assert current == ticket.status

        assert any(entry.field == "priority" for entry in histories)
        assert any(entry.field == "category" for entry in histories)
        assert any(entry.field == "assignee" for entry in histories)
        assert any(entry.field == "assignee" and entry.new_value is None for entry in histories)


def test_seeded_timestamps_are_utc_aware(tmp_path) -> None:
    database = create_temp_database(tmp_path)
    with database.session_factory() as session:
        SeedService(session).seed_if_empty()

    with database.session_factory() as session:
        user = session.scalar(select(User).limit(1))
        ticket = session.scalar(select(Ticket).limit(1))
        history = session.scalar(select(TicketHistory).limit(1))
        note = session.scalar(select(TicketNote).limit(1))

    for value in (user.created_at, ticket.created_at, ticket.updated_at, history.changed_at, note.created_at):
        assert value.tzinfo is not None
        assert value.utcoffset().total_seconds() == 0
