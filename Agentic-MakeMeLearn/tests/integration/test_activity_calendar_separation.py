from __future__ import annotations

from datetime import datetime, timezone, timedelta

from app.db.enums import (
    ActivityStatus,
    ActivityType,
    EventKind,
    EventSource,
    EventStatus,
    GoalDomain,
)
from app.repositories.activity_repository import ActivityRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.roadmap_repository import RoadmapRepository


async def test_moving_a_calendar_event_does_not_recreate_the_activity(session, user):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(
        goals.new(domain=GoalDomain.LEARNING, title="Learn Python")
    )

    roadmaps = RoadmapRepository(session, user.id)
    roadmap = await roadmaps.add(
        roadmaps.new(goal_id=goal.id, title="Python path", version=1)
    )
    module = await roadmaps.modules.add(
        roadmaps.modules.new(
            roadmap_id=roadmap.id,
            position=1,
            title="Functions",
            objectives=["Understand functions"],
            prerequisites=[],
        )
    )

    activities = ActivityRepository(session, user.id)
    activity = await activities.add(
        activities.new(
            module_id=module.id,
            title="Practice functions",
            activity_type=ActivityType.PRACTICE,
            estimated_minutes=30,
            status=ActivityStatus.PLANNED,
        )
    )

    calendar = CalendarRepository(session, user.id)
    start = datetime(2026, 1, 5, 19, 0, tzinfo=timezone.utc)
    event = await calendar.add(
        calendar.new(
            activity_id=activity.id,
            title="Python session",
            start_at=start,
            end_at=start + timedelta(minutes=30),
            timezone="UTC",
            kind=EventKind.FLEXIBLE,
            status=EventStatus.SCHEDULED,
            source=EventSource.AGENT,
        )
    )

    original_activity_id = activity.id
    original_title = activity.title
    original_minutes = activity.estimated_minutes

    event.start_at = start + timedelta(days=2)
    event.end_at = event.start_at + timedelta(minutes=30)
    event.status = EventStatus.MOVED
    await session.flush()

    assert activity.id == original_activity_id
    assert activity.title == original_title
    assert activity.estimated_minutes == original_minutes
    assert await activities.get(original_activity_id) is activity

    revision = await calendar.revisions.add(
        calendar.revisions.new(
            label="move-to-wednesday",
            snapshot={"events": [{"id": event.id, "start_at": event.start_at.isoformat()}]},
            parent_id=None,
        )
    )
    revisions = await calendar.revisions.list()
    assert [item.id for item in revisions] == [revision.id]
