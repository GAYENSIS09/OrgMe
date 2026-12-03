"""Human-in-the-loop approval schemas."""

from __future__ import annotations

from datetime import datetime

from app.db.enums import ApprovalStatus
from app.schemas.common import ORMModel


class ApprovalRead(ORMModel):
    id: str
    user_id: str
    run_id: str
    tool_name: str
    payload: dict
    status: ApprovalStatus
    decided_at: datetime | None


class ApprovalDecision(ORMModel):
    approved: bool
    reason: str | None = None
