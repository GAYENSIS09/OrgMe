"""Agent configuration and execution result schemas."""

from __future__ import annotations

from pydantic import Field

from app.db.enums import RunStatus
from app.schemas.approval import ApprovalRead
from app.schemas.common import ORMModel


class AgentProfile(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    description: str
    system_prompt: str
    tools: list[str] = Field(default_factory=list)
    subagents: list[str] = Field(default_factory=list)
    interrupt_on: dict[str, bool] = Field(default_factory=dict)
    model: str | None = None


class RunOutcome(ORMModel):
    run_id: str
    thread_id: str
    status: RunStatus
    answer: str | None = None
    approvals: list[ApprovalRead] = Field(default_factory=list)
