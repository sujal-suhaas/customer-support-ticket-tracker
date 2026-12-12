from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.schemas.tickets import UserRef

NoteBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]


class NoteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    body: NoteBody


class Note(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    body: str
    author: UserRef
    created_at: datetime


class NoteListResponse(BaseModel):
    items: list[Note]
