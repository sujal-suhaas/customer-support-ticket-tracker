from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

_MAX_SQLITE_INTEGER = 2**63 - 1

TicketTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
TicketDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]
CustomerName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
TicketPriority = Literal["Low", "Medium", "High", "Urgent"]
TicketCategory = Literal["Billing", "Technical", "Account", "General"]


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


class TicketCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    title: TicketTitle
    description: TicketDescription
    customer_name: CustomerName | None = None
    customer_email: EmailStr
    priority: TicketPriority
    category: TicketCategory
    assignee_id: Annotated[int, Field(ge=1, le=_MAX_SQLITE_INTEGER)] | None = None

    @field_validator("customer_email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> str:
        return str(value).strip().lower()


class TicketCreateResponse(BaseModel):
    ticket: TicketDetail
    temporary_password: str | None


class AgentOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class AgentListResponse(BaseModel):
    items: list[AgentOption]
