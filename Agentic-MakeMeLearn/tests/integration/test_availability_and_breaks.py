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


async def test_two_roadmaps_never_overlap(session, user, fake_model):
    first = await _roadmap(session, user, fake_model, count=2, minutes=60)
    second = await _roadmap(session, user, fake_model, count=2, minutes=60)
    service = SchedulingService(session, user.id)
    await service.schedule(
        ScheduleRequest(roadmap_id=first, start_date=_START, days=2)
    )
    await service.schedule(
        ScheduleRequest(roadmap_id=second, start_date=_START, days=2)
    )

    events = (
        await session.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.user_id == user.id)
            .where(CalendarEvent.kind == EventKind.FLEXIBLE)
        )
    ).all()
    ordered = sorted(events, key=lambda event: event.start_at)
    assert len(ordered) == 4
    for previous, current in zip(ordered, ordered[1:]):
        assert current.start_at >= previous.end_at


async def test_activities_are_spread_over_the_requested_horizon(
    session, user, fake_model
):
    roadmap_id = await _roadmap(session, user, fake_model, count=4, minutes=60)
    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap_id, start_date=_START, days=8)
    )

    events = (
        await session.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.user_id == user.id)
            .where(CalendarEvent.kind == EventKind.FLEXIBLE)
        )
    ).all()
    dates = sorted({event.start_at.date() for event in events})
    assert result.events_created == 4
    assert len(dates) == 4
    # Four activities over eight days must cover most of the horizon.
    assert (dates[-1] - dates[0]).days >= 5


async def test_sessions_are_spread_across_days(session, user, fake_model):
    roadmap_id = await _roadmap(session, user, fake_model, count=4, minutes=60)
    result = await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap_id, start_date=_START, days=4)
    )

    events = (
        await session.scalars(
            select(CalendarEvent)
            .where(CalendarEvent.user_id == user.id)
            .where(CalendarEvent.kind == EventKind.FLEXIBLE)
        )
    ).all()
    assert result.events_created == 4
    assert len({event.start_at.date() for event in events}) == 4
