"""Repository for persistent reminders."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import ReminderStatus
from app.db.models.reminder import Reminder
from app.repositories.base import UserScopedRepository


class ReminderRepository(UserScopedRepository[Reminder]):
    model = Reminder

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def create_once(
        self,
        *,
        calendar_event_id: str,
        offset_minutes: int,
        channel: str,
        next_due_at: datetime,
        idempotency_key: str,
    ) -> Reminder | None:
        result = await self.session.execute(
            self._base_query().where(Reminder.idempotency_key == idempotency_key)
        )
        if result.scalar_one_or_none() is not None:
            return None
        return await self.add(
            self.new(
                calendar_event_id=calendar_event_id,
                offset_minutes=offset_minutes,
                channel=channel,
                next_due_at=next_due_at,
                idempotency_key=idempotency_key,
                status=ReminderStatus.PENDING,
            )
        )

    async def list_due(self, now: datetime, *, limit: int = 100) -> list[Reminder]:
        result = await self.session.execute(
            select(Reminder)
            .where(Reminder.user_id == self.user_id)
            .where(Reminder.status == ReminderStatus.PENDING)
            .where(Reminder.next_due_at <= now)
            .order_by(Reminder.next_due_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_sent(self, reminder: Reminder) -> Reminder:
        self._assert_owner(reminder)
        reminder.status = ReminderStatus.SENT
        reminder.sent_at = utcnow()
        await self.session.flush()
        return reminder
