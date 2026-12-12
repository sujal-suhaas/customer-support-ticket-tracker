from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_agent
from app.db import get_db
from app.models import User
from app.models.constants import MAX_PAGE, MAX_SQLITE_INTEGER
from app.schemas.tickets import (
    TicketCreateRequest,
    TicketCreateResponse,
    TicketDetail,
    TicketListResponse,
    TicketSummary,
    TicketUpdateRequest,
)
from app.services.tickets import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])

StatusFilter = Literal["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"]
PriorityFilter = Literal["Low", "Medium", "High", "Urgent"]
CategoryFilter = Literal["Billing", "Technical", "Account", "General"]


@router.get("", response_model=TicketListResponse)
def list_tickets(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    q: Annotated[str | None, Query(max_length=200)] = None,
    status: StatusFilter | None = None,
    priority: PriorityFilter | None = None,
    category: CategoryFilter | None = None,
    assignee: str | None = None,
    page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> TicketListResponse:
    result = TicketService(db).list_tickets(
        user,
        q=q,
        status=status,
        priority=priority,
        category=category,
        assignee=assignee,
        page=page,
        page_size=page_size,
    )
    return TicketListResponse(
        items=[TicketSummary.model_validate(ticket) for ticket in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/{ticket_id}", response_model=TicketDetail)
def get_ticket(
    ticket_id: Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetail:
    ticket = TicketService(db).get_ticket(user, ticket_id)
    return TicketDetail.model_validate(ticket)


@router.patch("/{ticket_id}", response_model=TicketDetail)
def update_ticket(
    ticket_id: Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)],
    payload: TicketUpdateRequest,
    user: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> TicketDetail:
    ticket = TicketService(db).update_ticket(user, ticket_id, payload)
    return TicketDetail.model_validate(ticket)


@router.post("", status_code=201, response_model=TicketCreateResponse)
def create_ticket(
    payload: TicketCreateRequest,
    user: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> TicketCreateResponse:
    result = TicketService(db).create_ticket(user, payload)
    return TicketCreateResponse(
        ticket=TicketDetail.model_validate(result.ticket),
        temporary_password=result.temporary_password,
    )
