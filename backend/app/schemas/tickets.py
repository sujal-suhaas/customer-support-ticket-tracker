from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CustomerRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class UserRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TicketSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    customer: CustomerRef
    assignee: UserRef | None
    priority: str
    status: str
    category: str
    created_at: datetime
    updated_at: datetime


class TicketDetail(TicketSummary):
    description: str
    created_by: UserRef


class TicketListResponse(BaseModel):
    items: list[TicketSummary]
    total: int
    page: int
    page_size: int


class AgentOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class AgentListResponse(BaseModel):
    items: list[AgentOption]
