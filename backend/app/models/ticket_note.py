from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.db import Base
from app.models.types import UTCDateTime

if TYPE_CHECKING:
    from app.models.ticket import Ticket
    from app.models.user import User


class TicketNote(Base):
    __tablename__ = "ticket_notes"
    __table_args__ = (Index("ix_ticket_notes_ticket_created_at", "ticket_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="RESTRICT"), nullable=False
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)

    ticket: Mapped[Ticket] = relationship(back_populates="notes")
    author: Mapped[User] = relationship(back_populates="notes")
