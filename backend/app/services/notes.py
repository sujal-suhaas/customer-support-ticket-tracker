from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.time import utc_now
from app.models import Ticket, TicketNote, User
from app.schemas.notes import NoteCreateRequest


class NoteService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_notes(self, ticket_id: int) -> list[TicketNote]:
        self._ensure_ticket_exists(ticket_id)
        statement = (
            select(TicketNote)
            .options(joinedload(TicketNote.author))
            .where(TicketNote.ticket_id == ticket_id)
            .order_by(TicketNote.created_at.asc(), TicketNote.id.asc())
        )
        return list(self.db.scalars(statement).all())

    def create_note(
        self, agent: User, ticket_id: int, data: NoteCreateRequest
    ) -> TicketNote:
        self._ensure_ticket_exists(ticket_id)
        note = TicketNote(
            ticket_id=ticket_id,
            author=agent,
            body=data.body,
            created_at=utc_now(),
        )
        self.db.add(note)
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return note

    def _ensure_ticket_exists(self, ticket_id: int) -> None:
        exists = self.db.scalar(select(Ticket.id).where(Ticket.id == ticket_id))
        if exists is None:
            raise AppError(404, "not_found", "Ticket not found")
