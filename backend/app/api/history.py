from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.auth import require_agent
from app.db import get_db
from app.models import User
from app.models.constants import MAX_SQLITE_INTEGER
from app.schemas.history import HistoryEntry, HistoryListResponse
from app.services.history import HistoryService

router = APIRouter(prefix="/tickets", tags=["history"])


@router.get("/{ticket_id}/history", response_model=HistoryListResponse)
def list_history(
    ticket_id: Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)],
    _: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> HistoryListResponse:
    entries = HistoryService(db).list_history(ticket_id)
    return HistoryListResponse(
        items=[HistoryEntry.model_validate(entry) for entry in entries]
    )
