from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import require_agent
from app.db import get_db
from app.models import User
from app.schemas.tickets import AgentListResponse, AgentOption
from app.services.tickets import TicketService

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=AgentListResponse)
def list_agents(
    _: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> AgentListResponse:
    agents = TicketService(db).list_agents()
    return AgentListResponse(items=[AgentOption.model_validate(agent) for agent in agents])
