"""Goal management shared by learning, career, project, life and habits."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.models.goal import Goal
from app.repositories.activity_repository import ActivityRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.goal import GoalCreate, GoalRead, GoalUpdate


class GoalService:
    def __init__(self, session: AsyncSession, user_id: str) -> None:
        self.session = session
        self.user_id = user_id
        self.goals = GoalRepository(session, user_id)

    async def create(self, payload: GoalCreate) -> GoalRead:
        goal = await self.goals.add(self.goals.new(**payload.model_dump()))
        await self.session.commit()
        return GoalRead.model_validate(goal)

    async def get(self, goal_id: str) -> GoalRead:
        goal = await self.goals.get(goal_id)
        if goal is None:
            raise NotFoundError("Goal not found")
        return GoalRead.model_validate(goal)

    async def list(self, *, limit: int = 100) -> list[GoalRead]:
        return [
            GoalRead.model_validate(goal)
            for goal in await self.goals.list(
                limit=limit, order_by=Goal.created_at.desc()
            )
        ]

    async def delete(self, goal_id: str) -> None:
        """Delete a goal and its roadmaps, including their scheduled sessions."""

        goal = await self.goals.get(goal_id)
        if goal is None:
            raise NotFoundError("Goal not found")
        roadmaps = RoadmapRepository(self.session, self.user_id)
        activities = ActivityRepository(self.session, self.user_id)
        calendar = CalendarRepository(self.session, self.user_id)
        for roadmap in await roadmaps.list_for_goal(goal_id, limit=100):
            activity_ids = {
                activity.id
                for activity in await activities.list_for_roadmap(roadmap.id)
            }
            await calendar.delete_for_activities(activity_ids)
        await self.goals.delete(goal)
        await self.session.commit()

    async def update(self, goal_id: str, patch: GoalUpdate) -> GoalRead:
        goal = await self.goals.get(goal_id)
        if goal is None:
            raise NotFoundError("Goal not found")
        for key, value in patch.model_dump(exclude_unset=True, exclude_none=True).items():
            setattr(goal, key, value)
        await self.session.commit()
        return GoalRead.model_validate(goal)
