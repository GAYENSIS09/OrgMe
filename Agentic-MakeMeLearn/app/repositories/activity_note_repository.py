"""User-scoped repository for activity notes."""

from __future__ import annotations

from app.db.models.activity_note import ActivityNote
from app.repositories.base import UserScopedRepository


class ActivityNoteRepository(UserScopedRepository[ActivityNote]):
    model = ActivityNote

    async def list_for_activity(
        self, activity_id: str, *, limit: int = 100
    ) -> list[ActivityNote]:
        result = await self.session.execute(
            self._base_query()
            .where(ActivityNote.activity_id == activity_id)
            .order_by(ActivityNote.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
