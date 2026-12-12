from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.security import generate_temporary_password, hash_password
from app.core.time import utc_now
from app.models import Ticket, User
from app.schemas.tickets import TicketCreateRequest
from app.services.auth import normalize_email

_POSITIVE_INTEGER = re.compile(r"[0-9]+")
_MAX_SQLITE_INTEGER = 2**63 - 1


@dataclass(frozen=True)
class TicketListResult:
    items: list[Ticket]
    total: int
    page: int
    page_size: int


@dataclass(frozen=True)
class TicketCreateResult:
    ticket: Ticket
    temporary_password: str | None


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _is_email_conflict(exc: IntegrityError) -> bool:
    message = str(exc.orig).lower()
    return "unique" in message and "users.email" in message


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

    def create_ticket(self, agent: User, data: TicketCreateRequest) -> TicketCreateResult:
        email = normalize_email(data.customer_email)
        customer = self._find_user_by_email(email)
        if customer is not None:
            self._ensure_customer(customer)
            assignee = self._resolve_assignee(data.assignee_id)
            return self._create_ticket_record(agent, data, customer, assignee, None)

        customer_name = data.customer_name or ""
        if not customer_name:
            raise AppError(
                422,
                "validation_error",
                "Request validation failed",
                {"customer_name": "Required when creating a customer."},
            )

        assignee = self._resolve_assignee(data.assignee_id)
        agent_id = agent.id
        temporary_password = generate_temporary_password()
        customer = User(
            name=customer_name,
            email=email,
            password_hash=hash_password(temporary_password),
            role="customer",
        )
        self.db.add(customer)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            if not _is_email_conflict(exc):
                raise
            customer = self._find_user_by_email(email)
            if customer is None:
                raise
            self._ensure_customer(customer)
            recovered_agent = self.db.get(User, agent_id)
            if recovered_agent is None:
                raise AppError(401, "unauthenticated", "Authentication required")
            recovered_assignee = self._resolve_assignee(data.assignee_id)
            return self._create_ticket_record(
                recovered_agent, data, customer, recovered_assignee, None
            )

        return self._create_ticket_record(
            agent, data, customer, assignee, temporary_password
        )

    def _create_ticket_record(
        self,
        agent: User,
        data: TicketCreateRequest,
        customer: User,
        assignee: User | None,
        temporary_password: str | None,
    ) -> TicketCreateResult:
        now = utc_now()
        ticket = Ticket(
            title=data.title,
            description=data.description,
            customer=customer,
            assignee=assignee,
            created_by=agent,
            priority=data.priority,
            status="Open",
            category=data.category,
            created_at=now,
            updated_at=now,
        )
        self.db.add(ticket)
        try:
            self._commit()
        except Exception:
            self.db.rollback()
            raise
        return TicketCreateResult(ticket=ticket, temporary_password=temporary_password)

    def _commit(self) -> None:
        self.db.commit()

    def _resolve_assignee(self, assignee_id: int | None) -> User | None:
        if assignee_id is None:
            return None
        assignee = self.db.scalar(
            select(User).where(User.id == assignee_id, User.role == "agent")
        )
        if assignee is None:
            raise AppError(
                422,
                "validation_error",
                "Request validation failed",
                {"assignee_id": "Must identify an existing agent."},
            )
        return assignee

    def _find_user_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(func.lower(User.email) == email))

    def _ensure_customer(self, customer: User) -> None:
        if customer.role == "agent":
            raise AppError(409, "email_is_agent", "Email belongs to an agent")
