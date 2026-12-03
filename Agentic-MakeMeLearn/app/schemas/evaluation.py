"""Evaluation report schema."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EvaluationReport(BaseModel):
    user_id: str
    runs_total: int = 0
    runs_by_status: dict[str, int] = Field(default_factory=dict)
    approvals_by_status: dict[str, int] = Field(default_factory=dict)
    progress_events: int = 0
    unverified_claims: int = 0
    success_rate: float = 0.0
    grounding_rate: float = 0.0
    hitl_decision_rate: float = 0.0
    quality_score: float = 0.0
    notes: list[str] = Field(default_factory=list)


__all__ = ["EvaluationReport"]
