from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.db import Base
from app.models.types import UTCDateTime

if TYPE_CHECKING:
    from app.models.ticket_history import TicketHistory
    from app.models.ticket_note import TicketNote
    from app.models.user import User


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    created_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    priority: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    customer: Mapped[User] = relationship(back_populates="customer_tickets", foreign_keys=[customer_id])
    assignee: Mapped[User | None] = relationship(back_populates="assigned_tickets", foreign_keys=[assignee_id])
    created_by: Mapped[User] = relationship(back_populates="created_tickets", foreign_keys=[created_by_id])
    notes: Mapped[list[TicketNote]] = relationship(back_populates="ticket")
    history: Mapped[list[TicketHistory]] = relationship(back_populates="ticket")

    __table_args__ = (
        CheckConstraint(
            "priority IN ('Low', 'Medium', 'High', 'Urgent')", name="ck_tickets_priority"
        ),
        CheckConstraint(
            "status IN ('Open', 'In Progress', 'Awaiting Customer', 'Resolved', 'Closed')",
            name="ck_tickets_status",
        ),
        CheckConstraint(
            "category IN ('Billing', 'Technical', 'Account', 'General')",
            name="ck_tickets_category",
        ),
        CheckConstraint("updated_at >= created_at", name="ck_tickets_updated_at"),
    )


Index("ix_tickets_created_at_id", Ticket.created_at.desc(), Ticket.id.desc())
