"""Structured audit trail for sensitive actions."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class AuditEntry:
    user_id: str
    action: str
    resource_type: str
    resource_id: str
    details: dict
    at: datetime


class AuditTrail:
    """In-process audit sink; production can forward entries to a log pipeline."""

    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    def record(
        self,
        *,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        details: dict | None = None,
    ) -> AuditEntry:
        entry = AuditEntry(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            at=datetime.now(timezone.utc),
        )
        self.entries.append(entry)
        logger.info(
            "audit action=%s user=%s type=%s id=%s",
            action,
            user_id,
            resource_type,
            resource_id,
        )
        return entry


audit_trail = AuditTrail()
