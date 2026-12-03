"""Repository for user goals."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import GoalDomain, GoalStatus
from app.db.models.goal import Goal
from app.repositories.base import UserScopedRepository


class GoalRepository(UserScopedRepository[Goal]):
    model = Goal

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def list_by_domain(
        self, domain: GoalDomain, *, limit: int = 100
    ) -> list[Goal]:
        result = await self.session.execute(
            self._base_query()
            .where(Goal.domain == domain)
            .order_by(Goal.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_active(self, *, limit: int = 100) -> list[Goal]:
        result = await self.session.execute(
            self._base_query()
            .where(Goal.status == GoalStatus.ACTIVE)
            .order_by(Goal.priority.desc(), Goal.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())
