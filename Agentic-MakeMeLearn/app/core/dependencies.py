"""FastAPI dependencies binding authentication, session and repositories."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user_id
from app.db.session import get_db_session
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.progress_repository import ProgressRepository
from app.repositories.resource_repository import ResourceRepository
from app.repositories.roadmap_repository import RoadmapRepository


@dataclass
class UserContext:
    """All repositories are already scoped to ``user_id``."""

    session: AsyncSession
    user_id: str
    profiles: ProfileRepository
    preferences: PreferenceRepository
    goals: GoalRepository
    resources: ResourceRepository
    roadmaps: RoadmapRepository
    calendar: CalendarRepository
    progress: ProgressRepository
    outbox: OutboxRepository
    notifications: NotificationRepository


async def get_user_context(
    session: AsyncSession = Depends(get_db_session),
    user_id: str = Depends(get_current_user_id),
) -> UserContext:
    return UserContext(
        session=session,
        user_id=user_id,
        profiles=ProfileRepository(session, user_id),
        preferences=PreferenceRepository(session, user_id),
        goals=GoalRepository(session, user_id),
        resources=ResourceRepository(session, user_id),
        roadmaps=RoadmapRepository(session, user_id),
        calendar=CalendarRepository(session, user_id),
        progress=ProgressRepository(session, user_id),
        outbox=OutboxRepository(session, user_id),
        notifications=NotificationRepository(session, user_id),
    )
