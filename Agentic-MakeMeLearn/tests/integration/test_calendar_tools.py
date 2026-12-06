"""Calendar mutation tools: fixed routines, cancellation and reset."""

from __future__ import annotations

import json

from app.capabilities.tools.registry import ToolContext, build_tools
from app.db.enums import EventKind, EventStatus
from app.repositories.calendar_repository import CalendarRepository


async def test_create_cancel_and_reset_calendar_events(session, user, storage):
    context = ToolContext(session=session, user_id=user.id, storage=storage)
    tools = {tool.name: tool for tool in build_tools("planner", context)}

    created = json.loads(
        await tools["create_event"].ainvoke(
            {
                "title": "Sport",
                "start_at": "2027-01-04T17:30:00+00:00",
                "end_at": "2027-01-04T18:30:00+00:00",
                "repeat_days": 3,
            }
        )
    )
    assert created["count"] == 3

    calendar = CalendarRepository(session, user.id)
    active = await calendar.list_active()
    assert len(active) == 3
    assert all(event.kind == EventKind.FIXED for event in active)
    assert [event.start_at.day for event in active] == [4, 5, 6]

    cancelled = json.loads(
        await tools["cancel_event"].ainvoke({"event_id": active[0].id})
    )
    assert cancelled["status"] == EventStatus.CANCELLED.value

    # Fixed routines are kept unless the caller explicitly asks for them.
    preserved = json.loads(await tools["reset_schedule"].ainvoke({}))
    assert preserved["cancelled"] == 0
    assert len(await calendar.list_active()) == 2

    reset = json.loads(
        await tools["reset_schedule"].ainvoke({"include_fixed": True})
    )
    assert reset["cancelled"] == 2
    assert await calendar.list_active() == []


async def test_weekdays_only_skips_the_weekend(session, user, storage):
    context = ToolContext(session=session, user_id=user.id, storage=storage)
    tools = {tool.name: tool for tool in build_tools("planner", context)}

    # 2027-01-08 is a Friday: three days cover Friday, Saturday, Sunday.
    created = json.loads(
        await tools["create_event"].ainvoke(
            {
                "title": "Journal de stage",
                "start_at": "2027-01-08T19:00:00+00:00",
                "end_at": "2027-01-08T20:00:00+00:00",
                "weekdays_only": True,
                "repeat_days": 3,
            }
        )
    )
    assert created["count"] == 1

    active = await CalendarRepository(session, user.id).list_active()
    assert [event.start_at.weekday() for event in active] == [4]
