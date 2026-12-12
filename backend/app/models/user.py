from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.db import Base
from app.models.types import UTCDateTime

if TYPE_CHECKING:
    from app.models.ticket import Ticket
    from app.models.ticket_history import TicketHistory
    from app.models.ticket_note import TicketNote


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('agent', 'customer')", name="ck_users_role"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, index=True, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    customer_tickets: Mapped[list[Ticket]] = relationship(
        back_populates="customer", foreign_keys="Ticket.customer_id"
    )
    assigned_tickets: Mapped[list[Ticket]] = relationship(
        back_populates="assignee", foreign_keys="Ticket.assignee_id"
    )
    created_tickets: Mapped[list[Ticket]] = relationship(
        back_populates="created_by", foreign_keys="Ticket.created_by_id"
    )
    notes: Mapped[list[TicketNote]] = relationship(back_populates="author")
    history_entries: Mapped[list[TicketHistory]] = relationship(back_populates="changed_by")
