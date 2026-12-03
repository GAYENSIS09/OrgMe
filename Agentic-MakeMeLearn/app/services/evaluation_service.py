"""Operational evaluation computed from persisted run and approval data.

The score is deliberately auditable: every component is derived from rows the
user owns, and the formula is exposed in ``notes``.
"""

from __future__ import annotations

from collections import Counter

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ApprovalStatus, RunStatus
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.progress_repository import ProgressRepository
from app.repositories.run_repository import RunRepository
from app.schemas.evaluation import EvaluationReport

_TERMINAL = (RunStatus.SUCCEEDED, RunStatus.FAILED, RunStatus.CANCELLED)


class EvaluationService:
    def __init__(self, session: AsyncSession, user_id: str) -> None:
        self.runs = RunRepository(session, user_id)
        self.approvals = ApprovalRepository(session, user_id)
        self.progress = ProgressRepository(session, user_id)
        self.audit = AuditRepository(session, user_id)

    async def report(self) -> EvaluationReport:
        runs = await self.runs.list(limit=1000)
        approvals = await self.approvals.list(limit=1000)
        progress_events = await self.progress.list(limit=1000)
        audit_events = await self.audit.list_recent(limit=1000)

        run_counts = Counter(run.status.value for run in runs)
        approval_counts = Counter(item.status.value for item in approvals)
        unverified = sum(
            1
            for entry in audit_events
            if entry.action == "agent.run.failed"
            and "preuve d'exécution" in str(entry.details.get("error", ""))
        )

        terminal = sum(run_counts[status.value] for status in _TERMINAL)
        succeeded = run_counts[RunStatus.SUCCEEDED.value]
        success_rate = succeeded / terminal if terminal else 0.0
        grounding_rate = 1 - min(1.0, unverified / terminal) if terminal else 0.0
        total_approvals = len(approvals)
        decided = (
            approval_counts[ApprovalStatus.APPROVED.value]
            + approval_counts[ApprovalStatus.REJECTED.value]
        )
        hitl_rate = decided / total_approvals if total_approvals else 0.0
        quality = round(
            100 * (0.4 * success_rate + 0.4 * grounding_rate + 0.2 * hitl_rate),
            1,
        )
        return EvaluationReport(
            user_id=self.runs.user_id,
            runs_total=len(runs),
            runs_by_status=dict(run_counts),
            approvals_by_status=dict(approval_counts),
            progress_events=len(progress_events),
            unverified_claims=unverified,
            success_rate=round(success_rate, 3),
            grounding_rate=round(grounding_rate, 3),
            hitl_decision_rate=round(hitl_rate, 3),
            quality_score=quality,
            notes=[
                "Qualité = 40% succès + 40% effets vérifiés + 20% décisions HITL tranchées."
            ],
        )


__all__ = ["EvaluationService"]
