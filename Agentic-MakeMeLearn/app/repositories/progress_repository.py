"""Repository for user-confirmed progress events."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.progress import ProgressEvent
from app.repositories.base import UserScopedRepository


class ProgressRepository(UserScopedRepository[ProgressEvent]):
    model = ProgressEvent

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def list_for_activity(self, activity_id: str) -> list[ProgressEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(ProgressEvent.activity_id == activity_id)
            .order_by(ProgressEvent.created_at.desc())
        )
        return list(result.scalars().all())
