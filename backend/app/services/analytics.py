from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Ticket
from app.models.constants import CATEGORY_VALUES, STATUS_VALUES


@dataclass(frozen=True)
class AnalyticsResult:
    total: int
    by_status: list[tuple[str, int]]
    by_category: list[tuple[str, int]]


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_analytics(self) -> AnalyticsResult:
        total = self.db.scalar(select(func.count(Ticket.id))) or 0

        status_counts = {status: 0 for status in STATUS_VALUES}
        status_rows = self.db.execute(
            select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
        )
        for status, count in status_rows:
            status_counts[status] = count

        category_counts = {category: 0 for category in CATEGORY_VALUES}
        category_rows = self.db.execute(
            select(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category)
        )
        for category, count in category_rows:
            category_counts[category] = count

        return AnalyticsResult(
            total=total,
            by_status=[(status, status_counts[status]) for status in STATUS_VALUES],
            by_category=[
                (category, category_counts[category])
                for category in CATEGORY_VALUES
            ],
        )
