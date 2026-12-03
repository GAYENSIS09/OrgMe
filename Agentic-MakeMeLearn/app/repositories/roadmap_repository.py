"""Repository for roadmaps and their modules."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RoadmapStatus
from app.db.base import utcnow
from app.db.models.roadmap import Roadmap, RoadmapModule
from app.repositories.base import UserScopedRepository


class RoadmapRepository(UserScopedRepository[Roadmap]):
    model = Roadmap

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)
        self.modules = UserScopedRepository(session, user_id)
        self.modules.model = RoadmapModule

    async def list_for_goal(self, goal_id: str, *, limit: int = 50) -> list[Roadmap]:
        result = await self.session.execute(
            self._base_query()
            .where(Roadmap.goal_id == goal_id)
            .order_by(Roadmap.version.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def next_version(self, goal_id: str) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(Roadmap.version), 0)).where(
                Roadmap.user_id == self.user_id, Roadmap.goal_id == goal_id
            )
        )
        return int(result.scalar_one()) + 1

    async def list_modules(self, roadmap_id: str) -> list[RoadmapModule]:
        result = await self.session.execute(
            select(RoadmapModule)
            .where(RoadmapModule.user_id == self.user_id)
            .where(RoadmapModule.roadmap_id == roadmap_id)
            .order_by(RoadmapModule.position)
        )
        return list(result.scalars().all())

    async def list_active(self, *, limit: int = 100) -> list[Roadmap]:
        result = await self.session.execute(
            self._base_query()
            .where(Roadmap.status == RoadmapStatus.ACTIVE)
            .order_by(Roadmap.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def activate(self, roadmap: Roadmap) -> Roadmap:
        self._assert_owner(roadmap)
        roadmap.status = RoadmapStatus.ACTIVE
        roadmap.updated_at = utcnow()
        await self.session.flush()
        return roadmap
