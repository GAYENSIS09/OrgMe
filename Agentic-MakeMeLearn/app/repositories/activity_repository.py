"""Repository for pedagogical activities."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import ActivityStatus, RoadmapStatus
from app.db.models.activity import Activity
from app.db.models.roadmap import Roadmap, RoadmapModule
from app.repositories.base import UserScopedRepository


class ActivityRepository(UserScopedRepository[Activity]):
    model = Activity

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def list_by_status(
        self, status: ActivityStatus, *, limit: int = 100
    ) -> list[Activity]:
        result = await self.session.execute(
            self._base_query()
            .where(Activity.status == status)
            .order_by(Activity.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_roadmap(
        self, roadmap_id: str, *, limit: int = 500
    ) -> list[Activity]:
        result = await self.session.execute(
            self._base_query()
            .join(RoadmapModule, Activity.module_id == RoadmapModule.id)
            .join(Roadmap, RoadmapModule.roadmap_id == Roadmap.id)
            .where(Roadmap.id == roadmap_id)
            .where(Roadmap.user_id == self.user_id)
            .order_by(RoadmapModule.position, Activity.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_module(self, module_id: str) -> list[Activity]:
        result = await self.session.execute(
            self._base_query()
            .where(Activity.module_id == module_id)
            .order_by(Activity.created_at)
        )
        return list(result.scalars().all())

    async def list_by_ids(self, activity_ids: set[str]) -> list[Activity]:
        if not activity_ids:
            return []
        result = await self.session.execute(
            self._base_query().where(Activity.id.in_(activity_ids))
        )
        return list(result.scalars().all())

    async def set_status(self, activity: Activity, status: ActivityStatus) -> Activity:
        self._assert_owner(activity)
        activity.status = status
        activity.updated_at = utcnow()
        await self.session.flush()
        return activity

    async def list_schedulable(self, *, limit: int = 500) -> list[Activity]:
        result = await self.session.execute(
            self._base_query()
            .join(RoadmapModule, Activity.module_id == RoadmapModule.id)
            .join(Roadmap, RoadmapModule.roadmap_id == Roadmap.id)
            .where(Roadmap.status == RoadmapStatus.ACTIVE)
            .where(Roadmap.user_id == self.user_id)
            .where(Activity.status == ActivityStatus.PLANNED)
            .order_by(RoadmapModule.position, Activity.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())
