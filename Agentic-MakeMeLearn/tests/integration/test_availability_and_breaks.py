from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import select

from app.db.enums import EventKind, GoalDomain
from app.db.models.calendar_event import CalendarEvent
from app.repositories.goal_repository import GoalRepository
from app.schemas.calendar import ScheduleRequest
from app.schemas.preference import PreferredWindow, PreferenceUpdate
from app.services.learning_designer_service import LearningDesignerService
from app.services.preference_service import PreferenceService
from app.services.scheduling_service import SchedulingService

_START = datetime(2026, 2, 2, 0, 0, tzinfo=timezone.utc)  # Monday


def _design(count: int, minutes: int) -> str:
    return json.dumps(
        {
            "title": "Parcours disponibilité",
            "summary": "Parcours de test.",
            "modules": [
                {
                    "title": "Module",
                    "objectives": ["Objectif"],
                    "prerequisites": [],
                    "activities": [
                        {
                            "title": f"Activité {index + 1}",
                            "activity_type": "reading",
                            "estimated_minutes": minutes,
                            "objectives": ["Objectif"],
                            "strategy_tags": [],
                            "resource_id": None,
                        }
                        for index in range(count)
                    ],
                }
            ],
        },
        ensure_ascii=False,
    )


async def _roadmap(session, user, fake_model, count=4, minutes=60):
    repo = GoalRepository(session, user.id)
    goal = await repo.add(
        repo.new(domain=GoalDomain.LEARNING, title="Objectif", priority=5)
    )
    designer = LearningDesignerService(
        session, user.id, model=fake_model(_design(count, minutes))
    )
    roadmap = await designer.generate(goal.id)
    return roadmap.id


async def test_weekly_availability_restricts_days(session, user, fake_model):
    roadmap_id = await _roadmap(session, user, fake_model)
    await PreferenceService(session, user.id).update(
        PreferenceUpdate(
            preferred_windows=[PreferredWindow(start="09:00", end="12:00")],
            weekly_availability={"lun": ["14:00-16:00"], "mar": []},
        )
    )
    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap_id, start_date=_START, days=2)
    )

    events = (
        await session.scalars(select(CalendarEvent).where(CalendarEvent.user_id == user.id))
    ).all()
    assert result.events_created == 2
    assert events
    assert all(event.start_at.hour in (14, 15) for event in events)
    assert all(event.start_at.weekday() == 0 for event in events)


async def test_break_buffer_is_inserted_after_long_activity(session, user, fake_model):
    roadmap_id = await _roadmap(session, user, fake_model, count=1, minutes=60)
    await PreferenceService(session, user.id).update(
        PreferenceUpdate(break_after_min=30, break_duration_min=15)
    )
    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap_id, start_date=_START, days=1)
    )

    assert result.events_created == 1
    assert result.buffers_created == 1
    buffers = (
        await session.scalars(
            select(CalendarEvent).where(
                CalendarEvent.user_id == user.id,
                CalendarEvent.kind == EventKind.BUFFER,
            )
        )
    ).all()
    assert len(buffers) == 1
    assert buffers[0].title == "Pause"
    assert (buffers[0].end_at - buffers[0].start_at).total_seconds() == 15 * 60


async def test_weekly_goal_caps_scheduled_minutes(session, user, fake_model):
    roadmap_id = await _roadmap(session, user, fake_model, count=6, minutes=60)
    await PreferenceService(session, user.id).update(
        PreferenceUpdate(weekly_goal_minutes=120)
    )
    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap_id, start_date=_START, days=7)
    )

    assert result.weekly_goal_minutes == 120
    assert result.weekly_planned_minutes == 120
    assert result.events_created == 2
    assert len(result.omitted_activities) == 4
