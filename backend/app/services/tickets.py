from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import Ticket, User

_POSITIVE_INTEGER = re.compile(r"[0-9]+")
_MAX_SQLITE_INTEGER = 2**63 - 1


@dataclass(frozen=True)
class TicketListResult:
    items: list[Ticket]
    total: int
    page: int
    page_size: int


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _search_condition(q: str | None):
    if q is None:
        return None
    needle = q.strip()
    if not needle:
        return None

    pattern = f"%{_escape_like(needle.lower())}%"
    return or_(
        func.lower(Ticket.title).like(pattern, escape="\\"),
        Ticket.customer.has(
            or_(
                func.lower(User.name).like(pattern, escape="\\"),
                func.lower(User.email).like(pattern, escape="\\"),
            )
        ),
    )


class TicketService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_tickets(
        self,
        user: User,
        *,
        q: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        category: str | None = None,
        assignee: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> TicketListResult:
        conditions = []
        if user.role == "customer":
            conditions.append(Ticket.customer_id == user.id)
        if status is not None:
            conditions.append(Ticket.status == status)
        if priority is not None:
            conditions.append(Ticket.priority == priority)
        if category is not None:
            conditions.append(Ticket.category == category)

        search = _search_condition(q)
        if search is not None:
            conditions.append(search)

        assignee_filter = self._assignee_condition(assignee)
        if assignee_filter is not None:
            conditions.append(assignee_filter)

        total = self.db.scalar(select(func.count(Ticket.id)).where(*conditions)) or 0
        statement = (
            select(Ticket)
            .options(joinedload(Ticket.customer), joinedload(Ticket.assignee))
            .where(*conditions)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(statement).unique().all())
        return TicketListResult(items=items, total=total, page=page, page_size=page_size)

    def _assignee_condition(self, assignee: str | None):
        if assignee is None:
            return None
        if assignee == "unassigned":
            return Ticket.assignee_id.is_(None)

        fields = {"assignee": "Must identify an existing agent or 'unassigned'."}
        if not _POSITIVE_INTEGER.fullmatch(assignee):
            raise AppError(422, "validation_error", "Request validation failed", fields)

        assignee_id = int(assignee)
        if assignee_id < 1 or assignee_id > _MAX_SQLITE_INTEGER:
            raise AppError(422, "validation_error", "Request validation failed", fields)

        is_agent = self.db.scalar(
            select(User.id).where(User.id == assignee_id, User.role == "agent")
        )
        if is_agent is None:
            raise AppError(422, "validation_error", "Request validation failed", fields)
        return Ticket.assignee_id == assignee_id

    def get_ticket(self, user: User, ticket_id: int) -> Ticket:
        statement = (
            select(Ticket)
            .options(
                joinedload(Ticket.customer),
                joinedload(Ticket.assignee),
                joinedload(Ticket.created_by),
            )
            .where(Ticket.id == ticket_id)
        )
        if user.role == "customer":
            statement = statement.where(Ticket.customer_id == user.id)

        ticket = self.db.scalar(statement)
        if ticket is None:
            raise AppError(404, "not_found", "Ticket not found")
        return ticket

    def list_agents(self) -> list[User]:
        statement = (
            select(User)
            .where(User.role == "agent")
            .order_by(User.name.asc(), User.id.asc())
        )
        return list(self.db.scalars(statement).all())
