from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.tickets import TicketCategory, TicketStatus


class StatusCount(BaseModel):
    status: TicketStatus
    count: int = Field(ge=0)


class CategoryCount(BaseModel):
    category: TicketCategory
    count: int = Field(ge=0)


class AnalyticsResponse(BaseModel):
    total: int = Field(ge=0)
    by_status: list[StatusCount]
    by_category: list[CategoryCount]
