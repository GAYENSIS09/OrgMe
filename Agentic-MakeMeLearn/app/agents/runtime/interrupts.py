"""Helpers for LangGraph interrupt payloads."""

from __future__ import annotations

from datetime import datetime, timezone
from collections.abc import Sequence
from typing import Any

from langgraph.types import Interrupt

from app.db.enums import ApprovalStatus


def extract_interrupts(result: Any) -> list[Interrupt]:
    """Read pending interrupts from v1 or v2 graph outputs."""

    interrupts = getattr(result, "interrupts", None)
    if interrupts:
        return list(interrupts)
    if isinstance(result, dict):
        return list(result.get("__interrupt__") or [])
    return []


def approval_payload(interrupt: Interrupt) -> dict[str, Any]:
    """Reduce an interrupt value to a persistable approval request."""

    value = interrupt.value
    if not isinstance(value, dict):
        return {"reason": str(value), "interrupt_id": interrupt.id}

    actions = value.get("action_requests") or []
    if actions:
        first = actions[0]
        return {
            "interrupt_id": interrupt.id,
            "tool_name": first.get("name", "unknown"),
            "args": first.get("args", {}),
            "description": first.get("description", ""),
            "action_count": len(actions),
        }
    return {
        "interrupt_id": interrupt.id,
        "tool_name": value.get("name", "unknown"),
        "args": value.get("args", {}),
        "description": value.get("description", ""),
    }


def _reject(reason: str) -> dict[str, Any]:
    return {"type": "reject", "message": reason}


def _field(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        return item.get(name)
    return getattr(item, name, None)


def _is_expired(item: Any) -> bool:
    """Treat unreadable or past expiry metadata as expired (fail closed)."""

    raw = _field(item, "expires_at")
    if raw is None:
        return False
    if isinstance(raw, datetime):
        expiry = raw
    elif isinstance(raw, str):
        try:
            expiry = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return True
    else:
        return True
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    return expiry <= datetime.now(timezone.utc)


def decision_for_approval(approval: Any) -> dict[str, Any]:
    """Map a human decision to a LangGraph decision, failing closed.

    Only an explicit ``APPROVED`` status (or an explicit ``approved=True``
    boolean) produces ``approve``. Missing, pending, expired, rejected and
    unknown decisions all produce ``reject``.
    """

    if approval is None:
        return _reject("Aucune décision explicite n'a été fournie : action refusée.")
    if _is_expired(approval):
        return _reject("La décision a expiré : action refusée.")

    status = _field(approval, "status")
    if status is None:
        if _field(approval, "approved") is True:
            return {"type": "approve"}
        return _reject("Décision absente : action refusée.")

    normalized = str(getattr(status, "value", status)).strip().casefold()
    if normalized == ApprovalStatus.APPROVED.value:
        return {"type": "approve"}
    if normalized == ApprovalStatus.REJECTED.value:
        return _reject("L'utilisateur a refusé l'action.")
    if normalized == ApprovalStatus.PENDING.value:
        return _reject("La décision est encore en attente : action refusée.")
    return _reject("Décision inconnue : action refusée.")


def resume_decisions(
    interrupts: Sequence[Any], approvals: Sequence[Any]
) -> dict[str, Any]:
    """Build the batched ``Command(resume=...)`` payload.

    Approvals are matched to interrupts by id when possible and by insertion
    order otherwise. Anything that cannot be proven explicitly approved is
    rejected.
    """

    by_id = {
        getattr(item, "id", None): item
        for item in approvals
        if getattr(item, "id", None)
    }
    decisions: list[dict[str, Any]] = []
    for index, interrupt in enumerate(interrupts):
        approval = by_id.get(approval_payload(interrupt).get("interrupt_id"))
        if approval is None and index < len(approvals):
            approval = approvals[index]
        decisions.append(decision_for_approval(approval))
    return {"decisions": decisions}


def extract_answer(result: Any) -> str:
    """Return the last assistant text message from a graph result."""

    messages = result.get("messages", []) if isinstance(result, dict) else []
    for message in reversed(messages):
        content = getattr(message, "content", "")
        if not content:
            continue
        role = getattr(message, "type", "")
        if role == "ai":
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                text = "".join(
                    part.get("text", "")
                    for part in content
                    if isinstance(part, dict)
                    and part.get("type") == "text"
                    and isinstance(part.get("text"), str)
                )
                if text:
                    return text
    return ""


__all__ = [
    "approval_payload",
    "decision_for_approval",
    "extract_answer",
    "extract_interrupts",
    "resume_decisions",
]
