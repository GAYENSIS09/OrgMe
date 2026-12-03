"""Resume payload construction for interrupted runs."""

from __future__ import annotations

from typing import Any

from langgraph.types import Command

from app.agents.runtime.interrupts import decision_for_approval


def build_resume_command(
    pending: dict[str, Any], approvals: list[Any]
) -> Command:
    """Turn persisted approval decisions into a LangGraph resume command.

    Decisions that are missing, pending, expired or otherwise unknown are
    rejected; only an explicit approval resumes the sensitive action.
    """

    count = max(1, len(pending.get("interrupts") or []))
    ordered = sorted(
        approvals,
        key=lambda item: str(
            item.get("created_at")
            if isinstance(item, dict)
            else getattr(item, "created_at", "")
        ),
    )
    by_interrupt_id: dict[str, Any] = {}
    for index, payload in enumerate(pending.get("interrupts", [])):
        approval = ordered[index] if index < len(ordered) else None
        if approval is not None and isinstance(payload, dict):
            interrupt_id = payload.get("interrupt_id")
            if interrupt_id:
                by_interrupt_id[interrupt_id] = approval
    decisions: list[dict[str, Any]] = []
    for index in range(count):
        interrupt_id = (
            pending.get("interrupts", [])[index].get("interrupt_id")
            if index < len(pending.get("interrupts", []))
            and isinstance(pending["interrupts"][index], dict)
            else None
        )
        item = (
            by_interrupt_id.get(interrupt_id)
            if isinstance(interrupt_id, str)
            else None
        )
        if item is None and index < len(ordered):
            item = ordered[index]
        decisions.append(decision_for_approval(item))
    return Command(resume={"decisions": decisions})


__all__ = ["build_resume_command"]
