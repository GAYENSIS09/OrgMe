"""Repository for persisted audit records."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.audit_event import AuditEvent
from app.observability.audit import AuditEntry
from app.repositories.base import UserScopedRepository


class AuditRepository(UserScopedRepository[AuditEvent]):
    model = AuditEvent

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def flush(self, entries: Iterable[AuditEntry]) -> int:
        """Persist in-process entries idempotently.

        A deterministic primary key makes repeated flushes safe across process
        restarts, without dialect-specific upsert statements.
        """

        count = 0
        for entry in entries:
            if entry.user_id != self.user_id:
                continue
            identifier = str(
                uuid5(
                    NAMESPACE_URL,
                    "|".join(
                        (
                            entry.user_id,
                            entry.action,
                            entry.resource_type,
                            entry.resource_id,
                            entry.at.isoformat(),
                        )
                    ),
                )
            )
            await self.session.merge(
                self.new(
                    id=identifier,
                    action=entry.action,
                    resource_type=entry.resource_type,
                    resource_id=entry.resource_id,
                    details=entry.details,
                    at=entry.at,
                )
            )
            count += 1
        if count:
            await self.session.flush()
        return count

    async def list_recent(self, *, limit: int = 200) -> list[AuditEvent]:
        return await self.list(limit=limit, order_by=AuditEvent.at.desc())

    async def delete_before(self, cutoff: datetime) -> int:
        result = await self.session.execute(
            delete(AuditEvent).where(AuditEvent.at < cutoff)
        )
        rowcount = getattr(result, "rowcount", 0)
        return int(rowcount or 0)
