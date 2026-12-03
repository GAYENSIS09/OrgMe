"""Retention policy for persisted audit events."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.base import utcnow
from app.repositories.audit_repository import AuditRepository


class AuditRetentionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audits = AuditRepository(session, "system")

    async def purge_expired(self) -> int:
        settings = get_settings()
        days = max(1, int(settings.audit_retention_days))
        cutoff = utcnow() - timedelta(days=days)
        deleted = await self.audits.delete_before(cutoff)
        await self.session.commit()
        return deleted
