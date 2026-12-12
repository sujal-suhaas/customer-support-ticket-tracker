from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.auth import require_agent
from app.db import get_db
from app.models import User
from app.models.constants import MAX_SQLITE_INTEGER
from app.schemas.notes import Note, NoteCreateRequest, NoteListResponse
from app.services.notes import NoteService

router = APIRouter(prefix="/tickets", tags=["notes"])


@router.get("/{ticket_id}/notes", response_model=NoteListResponse)
def list_notes(
    ticket_id: Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)],
    _: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> NoteListResponse:
    notes = NoteService(db).list_notes(ticket_id)
    return NoteListResponse(items=[Note.model_validate(note) for note in notes])


@router.post("/{ticket_id}/notes", status_code=201, response_model=Note)
def create_note(
    ticket_id: Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)],
    payload: NoteCreateRequest,
    user: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> Note:
    note = NoteService(db).create_note(user, ticket_id, payload)
    return Note.model_validate(note)
