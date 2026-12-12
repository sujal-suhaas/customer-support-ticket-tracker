from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Ticket, TicketHistory, TicketNote, User
from app.models.constants import STATUS_TRANSITIONS

DEMO_PASSWORD = "Demo1234!"
SEED_ANCHOR = datetime(2026, 11, 12, 8, 0, tzinfo=timezone.utc)

DEMO_USERS = (
    ("Avery Agent", "agent1@example.com", "agent"),
    ("Blake Agent", "agent2@example.com", "agent"),
    ("Casey Customer", "customer1@example.com", "customer"),
    ("Drew Customer", "customer2@example.com", "customer"),
    ("Emery Customer", "customer3@example.com", "customer"),
)

TICKET_TITLES = {
    "Billing": (
        "Duplicate charge on invoice",
        "Refund has not arrived",
        "Charged after cancelling",
        "Invoice shows the wrong plan",
        "Payment failed without a reason",
        "Need a copy of last month's invoice",
        "Discount missing from renewal",
        "Tax amount looks incorrect",
    ),
    "Technical": (
        "App crashes when uploading a file",
        "Login page returns an error",
        "Notifications arrive late",
        "Report export is blank",
        "Dashboard does not load on mobile",
        "Search returns no results",
        "Password reset link expired",
        "Two-factor codes are rejected",
    ),
    "Account": (
        "Cannot update account email",
        "Account locked after password reset",
        "Need to merge two accounts",
        "Company name is misspelled",
        "Add a second billing contact",
        "Access removed for a teammate",
        "Account shows the wrong timezone",
    ),
    "General": (
        "Question about support hours",
        "Feature request for saved filters",
        "Need help finding a setting",
        "Request for a product walkthrough",
        "Question about data retention",
        "Suggestion for the help centre",
        "Clarification on plan limits",
    ),
}

NOTE_BODIES = (
    "Reproduced on staging and collecting server logs.",
    "Requested the invoice number from the customer.",
    "Customer supplied the invoice number in a follow-up.",
    "Waiting on the billing provider before the next update.",
    "Confirmed the mobile layout issue in Safari.",
    "Escalated to the account team for the merge request.",
)


@dataclass(frozen=True)
class SeedTicket:
    title: str
    description: str
    customer_index: int
    assignee_index: int | None
    created_by_index: int
    priority: str
    status: str
    category: str
    created_at: datetime


def _ticket_specs() -> list[SeedTicket]:
    priorities = ("Low", "Medium", "High", "Urgent") * 7 + ("Low", "Medium")
    categories = ("Billing", "Technical", "Account", "General") * 7 + ("Billing", "Technical")
    statuses = ("Open", "In Progress", "Awaiting Customer", "Resolved", "Closed") * 2
    unassigned = {1, 7, 13, 20}
    title_positions = {category: 0 for category in TICKET_TITLES}
    specs: list[SeedTicket] = []

    for index in range(30):
        category = categories[index]
        title = TICKET_TITLES[category][title_positions[category]]
        title_positions[category] += 1
        created_at = SEED_ANCHOR + timedelta(days=index, hours=(index * 7) % 9)
        specs.append(
            SeedTicket(
                title=title,
                description=f"The customer reported: {title}. Please investigate and follow up.",
                customer_index=index // 10,
                assignee_index=None if index in unassigned else index % 2,
                created_by_index=(index + 1) % 2,
                priority=priorities[index],
                status=statuses[index % 10],
                category=category,
                created_at=created_at,
            )
        )
    return specs


def _status_path(status: str) -> tuple[str, ...]:
    if status == "Open":
        return ()
    if status == "In Progress":
        return ("In Progress",)
    if status == "Awaiting Customer":
        return ("In Progress", "Awaiting Customer")
    if status == "Resolved":
        return ("In Progress", "Resolved")
    return ("In Progress", "Resolved", "Closed")


def _different_value(current: str, alternatives: tuple[str, ...]) -> str:
    return next(value for value in alternatives if value != current)


class SeedService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def seed_if_empty(self) -> bool:
        if self.session.scalar(select(func.count(User.id))):
            return False
        try:
            self._insert_demo_data()
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return True

    def _insert_demo_data(self) -> None:
        password_hash = hash_password(DEMO_PASSWORD)
        users = [
            User(
                name=name,
                email=email,
                password_hash=password_hash,
                role=role,
                created_at=SEED_ANCHOR - timedelta(days=1),
            )
            for name, email, role in DEMO_USERS
        ]
        self.session.add_all(users)
        self.session.flush()

        agents = [users[0], users[1]]
        customers = users[2:]
        tickets: list[tuple[Ticket, SeedTicket]] = []

        for spec in _ticket_specs():
            assignee = agents[spec.assignee_index] if spec.assignee_index is not None else None
            ticket = Ticket(
                title=spec.title,
                description=spec.description,
                customer_id=customers[spec.customer_index].id,
                assignee_id=assignee.id if assignee is not None else None,
                created_by_id=agents[spec.created_by_index].id,
                priority=spec.priority,
                status=spec.status,
                category=spec.category,
                created_at=spec.created_at,
                updated_at=spec.created_at,
            )
            tickets.append((ticket, spec))

        self.session.add_all(ticket for ticket, _ in tickets)
        self.session.flush()

        history_entries: list[TicketHistory] = []
        for index, (ticket, spec) in enumerate(tickets):
            events: list[tuple[str, str | None, str | None]] = []
            previous_status = "Open"
            for next_status in _status_path(spec.status):
                if next_status not in STATUS_TRANSITIONS[previous_status]:
                    raise ValueError(f"Invalid seeded transition: {previous_status} -> {next_status}")
                events.append(("status", previous_status, next_status))
                previous_status = next_status

            if index % 3 == 0:
                old_priority = _different_value(spec.priority, ("Low", "Medium"))
                events.append(("priority", old_priority, spec.priority))
            if index % 4 == 1:
                old_category = _different_value(spec.category, ("Billing", "General"))
                events.append(("category", old_category, spec.category))
            if spec.assignee_index is None:
                events.append(("assignee", agents[index % 2].name, None))
            elif index % 6 == 2:
                current_agent = agents[spec.assignee_index]
                old_agent = agents[1 - spec.assignee_index]
                events.append(("assignee", old_agent.name, current_agent.name))

            for event_index, (field, old_value, new_value) in enumerate(events):
                history_entries.append(
                    TicketHistory(
                        ticket_id=ticket.id,
                        changed_by_id=agents[(index + event_index) % 2].id,
                        field=field,
                        old_value=old_value,
                        new_value=new_value,
                        changed_at=spec.created_at + timedelta(hours=3 + event_index * 3),
                    )
                )
            if events:
                ticket.updated_at = spec.created_at + timedelta(hours=3 + (len(events) - 1) * 3)

        self.session.add_all(history_entries)

        note_ticket_indexes = (0, 1, 1, 4, 7, 12)
        notes = [
            TicketNote(
                ticket_id=tickets[ticket_index][0].id,
                author_id=agents[note_index % 2].id,
                body=body,
                created_at=tickets[ticket_index][1].created_at
                + timedelta(hours=2 + note_index),
            )
            for note_index, (ticket_index, body) in enumerate(
                zip(note_ticket_indexes, NOTE_BODIES, strict=True)
            )
        ]
        self.session.add_all(notes)
