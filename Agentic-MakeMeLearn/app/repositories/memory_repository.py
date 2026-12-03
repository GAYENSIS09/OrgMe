"""User-scoped repository for long-term memory entries."""

from __future__ import annotations

from sqlalchemy import String, cast, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory import MemoryEntry
from app.repositories.base import UserScopedRepository


class MemoryRepository(UserScopedRepository[MemoryEntry]):
    model = MemoryEntry

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def search(self, query: str, *, limit: int = 20) -> list[MemoryEntry]:
        pattern = f"%{query.strip()}%"
        result = await self.session.execute(
            self._base_query()
            .where(
                or_(
                    MemoryEntry.content.ilike(pattern),
                    cast(MemoryEntry.tags, String).like(pattern),
                )
            )
            .order_by(MemoryEntry.importance.desc(), MemoryEntry.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_recent(self, *, limit: int = 50) -> list[MemoryEntry]:
        return await self.list(
            limit=limit, order_by=MemoryEntry.created_at.desc()
        )
