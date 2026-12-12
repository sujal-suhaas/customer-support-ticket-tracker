from __future__ import annotations

ROLE_VALUES = ("agent", "customer")
PRIORITY_VALUES = ("Low", "Medium", "High", "Urgent")
STATUS_VALUES = ("Open", "In Progress", "Awaiting Customer", "Resolved", "Closed")
CATEGORY_VALUES = ("Billing", "Technical", "Account", "General")
HISTORY_FIELD_VALUES = ("status", "priority", "category", "assignee")
MAX_SQLITE_INTEGER = 2**63 - 1
MAX_PAGE = 1_000_000

STATUS_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "Open": ("In Progress",),
    "In Progress": ("Awaiting Customer", "Resolved"),
    "Awaiting Customer": ("In Progress", "Resolved"),
    "Resolved": ("Closed", "In Progress"),
    "Closed": (),
}
