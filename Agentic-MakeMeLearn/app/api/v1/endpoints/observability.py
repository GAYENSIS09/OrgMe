"""Observability read endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.dependencies import UserContext, get_user_context
from app.observability import metrics
from app.repositories.audit_repository import AuditRepository

router = APIRouter(prefix="/observability", tags=["observability"])


@router.get("/metrics")
async def read_metrics(
    _context: UserContext = Depends(get_user_context),
) -> dict[str, float]:
    """Process counters, restricted to authenticated users."""

    return metrics.snapshot()


@router.get("/audit")
async def read_audit(
    context: UserContext = Depends(get_user_context),
) -> list[dict]:
    """Recent persisted audit entries, always scoped to the caller."""

    repository = AuditRepository(context.session, context.user_id)
    return [
        {
            "user_id": entry.user_id,
            "action": entry.action,
            "resource_type": entry.resource_type,
            "resource_id": entry.resource_id,
            "details": entry.details,
            "at": entry.at.isoformat(),
        }
        for entry in await repository.list_recent(limit=500)
        if entry.user_id == context.user_id
    ]
