from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.db.enums import EventKind, EventSource, EventStatus, GoalDomain
from app.db.models.activity import Activity
from app.db.models.calendar_event import CalendarEvent
from app.db.models.outbox import OutboxEvent
from app.db.models.reminder import Reminder
from app.db.models.schedule_revision import ScheduleRevision
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.goal_repository import GoalRepository
from app.schemas.calendar import ScheduleRequest
from app.services.calendar_service import CalendarService
from app.services.learning_designer_service import LearningDesignerService
from app.services.scheduling_service import SchedulingService


async def _goal(session, user_id, domain=GoalDomain.LEARNING):
    repo = GoalRepository(session, user_id)
    return await repo.add(
        repo.new(domain=domain, title=f"Objectif {domain.value}", priority=7)
    )


def _design_json(resource_id: str | None = None) -> str:
    return json.dumps(
        {
            "title": "Parcours généré par le modèle",
            "summary": "Parcours pédagogique validé par le service.",
            "modules": [
                {
                    "title": f"Module {number}",
                    "objectives": [f"Objectif module {number}"],
                    "prerequisites": [],
                    "activities": [
                        {
                            "title": f"Activité {number}-{index + 1}",
                            "activity_type": activity_type,
                            "estimated_minutes": 30,
                            "objectives": ["Objectif activité"],
                            "strategy_tags": [],
                            "resource_id": resource_id,
                        }
                        for index, activity_type in enumerate(("reading", "practice"))
                    ],
                }
                for number in (1, 2)
            ],
        },
        ensure_ascii=False,
    )


async def test_designer_creates_versioned_roadmap_for_every_domain(
    session, user, fake_model
):
    service = LearningDesignerService(
        session, user.id, model=fake_model(_design_json())
    )

    for domain in GoalDomain:
        goal = await _goal(session, user.id, domain)
        roadmap = await service.generate(goal.id)
        assert roadmap.version == 1
        read = await service.read(roadmap.id)
        assert read.modules
        assert all(module.activities for module in read.modules)
        assert all(
            activity.depends_on or index == 0
            for index, module in enumerate(read.modules)
            for activity in module.activities
        )

        second = await service.generate(goal.id)
        assert second.version == 2

    count = await session.scalar(select(func.count()).select_from(Activity))
    assert count >= 4 * len(GoalDomain)


async def test_scheduling_preserves_fixed_events_and_writes_revision(
    session, user, fake_model
):
    designer = LearningDesignerService(
        session, user.id, model=fake_model(_design_json())
    )
    goal = await _goal(session, user.id)
    roadmap = await designer.generate(goal.id)

    calendar = CalendarRepository(session, user.id)
    start = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    await calendar.add(
        calendar.new(
            activity_id=None,
            title="Cours universitaire",
            start_at=start,
            end_at=start + timedelta(hours=1),
            timezone="UTC",
            kind=EventKind.FIXED,
            status=EventStatus.SCHEDULED,
            source=EventSource.IMPORT,
        )
    )
    await session.flush()

    from app.services.scheduling_service import SchedulingService

    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap.id, start_date=start, days=3)
    )

    assert result.events_created > 0
    assert result.fixed_events_preserved == 1
    assert result.revision_id

    fixed = (
        await session.scalars(
            select(CalendarEvent).where(CalendarEvent.title == "Cours universitaire")
        )
    ).one()
    assert fixed.start_at.replace(tzinfo=timezone.utc) == start

    revision = await session.get(ScheduleRevision, result.revision_id)
    assert revision is not None
    assert revision.snapshot["events"][0]["title"] == "Cours universitaire"

    reminders = (await session.scalars(select(Reminder))).all()
    assert len(reminders) == result.events_created

    event_types = {
        event.event_type for event in (await session.scalars(select(OutboxEvent))).all()
    }
    assert "ROADMAP_CREATED" in event_types
    assert "SCHEDULE_REVISED" in event_types


async def test_source_resource_is_linked_to_generated_roadmap(
    session, user, storage, settings, fake_model
):
    from app.services.file_service import FileService
    from app.services.resource_service import ResourceService

    upload = await FileService(
        session,
        user.id,
        storage,
        ResourceService(session, user.id),
        max_upload_bytes=settings.max_upload_bytes,
    ).upload_pdf("source.pdf", b"%PDF-1.4 source")

    goal = await _goal(session, user.id)
    service = LearningDesignerService(
        session, user.id, model=fake_model(_design_json(upload.resource_id))
    )
    roadmap = await service.generate(goal.id, source_resource_id=upload.resource_id)
    assert roadmap.source_resource_id == upload.resource_id

    read = await service.read(roadmap.id)
    linked = [
        activity
        for module in read.modules
        for activity in module.activities
        if activity.resource_id == upload.resource_id
    ]
    assert linked


async def test_calendar_event_returns_flexible_activity_and_its_resources(
    session, user, fake_model
):
    payload = json.loads(_design_json())
    payload["attributes"] = {"courses": [{"name": "Biologie", "color": "#2b6"}]}
    payload["modules"][0]["attributes"] = {"chapter": "Cellule"}
    activity = payload["modules"][0]["activities"][0]
    activity["activity_type"] = "field_observation"
    activity["attributes"] = {"location": "laboratoire"}
    activity["resources"] = [
        {
            "title": "Vidéo de référence",
            "kind": "video",
            "url": "https://example.com/video",
        }
    ]

    goal = await _goal(session, user.id)
    designer = LearningDesignerService(
        session, user.id, model=fake_model(json.dumps(payload))
    )
    roadmap = await designer.generate(
        goal.id, extra_context=["Ressource vidéo : https://example.com/video"]
    )
    roadmap_read = await designer.read(roadmap.id)
    assert roadmap_read.attributes["courses"][0]["name"] == "Biologie"
    assert roadmap_read.modules[0].attributes["chapter"] == "Cellule"

    start = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
    await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap.id, start_date=start, days=1)
    )

    events = await CalendarService(session, user.id).list_between(
        start, start + timedelta(days=1)
    )
    event = next(item for item in events if item.activity is not None)
    assert event.activity.activity_type == "field_observation"
    assert event.activity.objectives == ["Objectif activité"]
    assert event.activity.attributes == {"location": "laboratoire"}
    assert event.activity.resources[0].title == "Vidéo de référence"
    assert str(event.activity.resources[0].url) == "https://example.com/video"
    event_json = event.model_dump(mode="json")
    assert event_json["activity"]["resources"][0]["url"] == "https://example.com/video"
