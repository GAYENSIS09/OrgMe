from __future__ import annotations

from sqlalchemy import select

from app.db.enums import ActivityStatus, GoalDomain
from app.db.models.activity_note import ActivityNote
from app.db.models.outbox import OutboxEvent
from app.repositories.activity_repository import ActivityRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.activity_note import ActivityNoteCreate
from app.services.activity_note_service import ActivityNoteService


async def test_activity_notes_are_saved_and_listed(session, user):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(
        goals.new(domain=GoalDomain.LEARNING, title="Objectif", priority=5)
    )
    roadmaps = RoadmapRepository(session, user.id)
    roadmap = await roadmaps.add(
        roadmaps.new(goal_id=goal.id, title="Parcours", version=1)
    )
    module = await roadmaps.modules.add(
        roadmaps.modules.new(
            roadmap_id=roadmap.id,
            position=1,
            title="Module",
            objectives=[],
            prerequisites=[],
        )
    )
    activities = ActivityRepository(session, user.id)
    activity = await activities.add(
        activities.new(
            module_id=module.id,
            title="Lecture",
            activity_type="reading",
            estimated_minutes=30,
            status=ActivityStatus.PLANNED,
        )
    )

    service = ActivityNoteService(session, user.id)
    saved = await service.add_note(
        activity.id,
        ActivityNoteCreate(
            title="À retenir", content="Relire le chapitre", rating=4
        ),
    )

    assert saved.title == "À retenir"
    assert saved.content == "Relire le chapitre"
    assert saved.rating == 4
    assert [note.id for note in await service.list_notes(activity.id)] == [saved.id]
    assert await session.scalar(
        select(OutboxEvent).where(OutboxEvent.event_type == "NOTE_ADDED")
    )
    assert await session.get(ActivityNote, saved.id) is not None
