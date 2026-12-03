"""Repository for calendar events and schedule revisions."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import EventStatus
from app.db.models.calendar_event import CalendarEvent
from app.db.models.schedule_revision import ScheduleRevision
from app.repositories.base import UserScopedRepository


class CalendarRepository(UserScopedRepository[CalendarEvent]):
    model = CalendarEvent

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)
        self.revisions: UserScopedRepository[ScheduleRevision] = UserScopedRepository(
            session, user_id
        )
        self.revisions.model = ScheduleRevision

    async def list_between(
        self, start: datetime, end: datetime, *, limit: int = 500
    ) -> list[CalendarEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(CalendarEvent.start_at >= start)
            .where(CalendarEvent.start_at < end)
            .order_by(CalendarEvent.start_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_external_id(self, external_id: str) -> CalendarEvent | None:
        result = await self.session.execute(
            self._base_query().where(CalendarEvent.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def list_for_activity(self, activity_id: str) -> list[CalendarEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(CalendarEvent.activity_id == activity_id)
            .order_by(CalendarEvent.start_at)
        )
        return list(result.scalars().all())

    async def list_active(self, *, limit: int = 500) -> list[CalendarEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(CalendarEvent.status.in_([EventStatus.SCHEDULED, EventStatus.MOVED]))
            .order_by(CalendarEvent.start_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_latest_revision(self) -> ScheduleRevision | None:
        result = await self.session.execute(
            select(ScheduleRevision)
            .where(ScheduleRevision.user_id == self.user_id)
            .order_by(ScheduleRevision.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
