"""Agent run schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.db.enums import RunStatus
from app.schemas.approval import ApprovalRead
from app.schemas.common import ORMModel


class RunRead(ORMModel):
    id: str
    user_id: str
    conversation_id: str | None
    agent_name: str
    status: RunStatus
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None
    input_data: dict = Field(default_factory=dict)
    output_data: dict = Field(default_factory=dict)


class RunDetail(RunRead):
    approvals: list[ApprovalRead] = Field(default_factory=list)
