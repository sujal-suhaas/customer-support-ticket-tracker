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
    model_validator,
)

from app.models.constants import MAX_SQLITE_INTEGER

TicketTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
TicketDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]
CustomerName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
TicketPriority = Literal["Low", "Medium", "High", "Urgent"]
TicketCategory = Literal["Billing", "Technical", "Account", "General"]
TicketStatus = Literal["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"]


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
    assignee_id: Annotated[int, Field(ge=1, le=MAX_SQLITE_INTEGER)] | None = None

    @field_validator("customer_email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> str:
        return str(value).strip().lower()


class TicketCreateResponse(BaseModel):
    ticket: TicketDetail
    temporary_password: str | None


class TicketUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    title: TicketTitle | None = None
    description: TicketDescription | None = None
    priority: TicketPriority | None = None
    category: TicketCategory | None = None
    assignee_id: Annotated[int, Field(ge=1, le=MAX_SQLITE_INTEGER)] | None = None
    status: TicketStatus | None = None

    @field_validator("title", "description", "priority", "category", "status")
    @classmethod
    def reject_explicit_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Field cannot be null.")
        return value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> TicketUpdateRequest:
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied.")
        return self


class AgentOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class AgentListResponse(BaseModel):
    items: list[AgentOption]
