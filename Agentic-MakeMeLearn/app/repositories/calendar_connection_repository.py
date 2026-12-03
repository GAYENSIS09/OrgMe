"""Repository for external calendar OAuth connections."""

from __future__ import annotations

from sqlalchemy import select

from app.db.enums import CalendarProvider
from app.db.models.calendar_connection import CalendarConnection
from app.repositories.base import UserScopedRepository


class CalendarConnectionRepository(UserScopedRepository[CalendarConnection]):
    model = CalendarConnection

    async def get_by_provider(self, provider: CalendarProvider) -> CalendarConnection | None:
        result = await self.session.execute(
            self._base_query().where(CalendarConnection.provider == provider)
        )
        return result.scalar_one_or_none()

    async def get_by_state(self, state: str) -> CalendarConnection | None:
        result = await self.session.execute(
            select(CalendarConnection).where(CalendarConnection.state == state)
        )
        return result.scalar_one_or_none()