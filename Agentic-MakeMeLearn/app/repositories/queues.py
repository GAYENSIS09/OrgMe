"""Queue-style repository queries used only by workers.

These classes live in the repository layer so the rest of the application
never composes cross-user SQL. Once a row is selected, workers recreate the
normal user-scoped repositories before touching user data.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import OutboxStatus, ReminderStatus
from app.db.models.outbox import OutboxEvent
from app.db.models.reminder import Reminder


class OutboxQueueRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_pending(self, *, limit: int = 100) -> list[OutboxEvent]:
        result = await self.session.execute(
            select(OutboxEvent)
            .where(OutboxEvent.status == OutboxStatus.PENDING)
            .order_by(OutboxEvent.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get(self, event_id: str) -> OutboxEvent | None:
        result = await self.session.execute(
            select(OutboxEvent).where(OutboxEvent.id == event_id)
        )
        return result.scalar_one_or_none()


class ReminderQueueRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_due(self, now: datetime, *, limit: int = 100) -> list[Reminder]:
        result = await self.session.execute(
            select(Reminder)
            .where(Reminder.status == ReminderStatus.PENDING)
            .where(Reminder.next_due_at <= now)
            .order_by(Reminder.next_due_at)
            .limit(limit)
        )
        return list(result.scalars().all())
