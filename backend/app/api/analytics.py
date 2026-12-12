from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import require_agent
from app.db import get_db
from app.models import User
from app.schemas.analytics import AnalyticsResponse, CategoryCount, StatusCount
from app.services.analytics import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_analytics(
    _: User = Depends(require_agent),
    db: Session = Depends(get_db),
) -> AnalyticsResponse:
    result = AnalyticsService(db).get_analytics()
    return AnalyticsResponse(
        total=result.total,
        by_status=[
            StatusCount(status=status, count=count)
            for status, count in result.by_status
        ],
        by_category=[
            CategoryCount(category=category, count=count)
            for category, count in result.by_category
        ],
    )
