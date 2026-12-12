from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.tickets import UserRef

HistoryField = Literal["status", "priority", "category", "assignee"]


class HistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    field: HistoryField
    old_value: str | None
    new_value: str | None
    changed_by: UserRef
    changed_at: datetime


class HistoryListResponse(BaseModel):
    items: list[HistoryEntry]