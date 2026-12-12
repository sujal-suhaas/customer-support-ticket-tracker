from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import Ticket, TicketHistory


class HistoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_history(self, ticket_id: int) -> list[TicketHistory]:
        self._ensure_ticket_exists(ticket_id)
        statement = (
            select(TicketHistory)
            .options(joinedload(TicketHistory.changed_by))
            .where(TicketHistory.ticket_id == ticket_id)
            .order_by(TicketHistory.changed_at.asc(), TicketHistory.id.asc())
        )
        return list(self.db.scalars(statement).all())

    def _ensure_ticket_exists(self, ticket_id: int) -> None:
        exists = self.db.scalar(select(Ticket.id).where(Ticket.id == ticket_id))
        if exists is None:
            raise AppError(404, "not_found", "Ticket not found")