"""Deleting conversations, goals and roadmaps must clean their dependants."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.db.models.calendar_event import CalendarEvent
from app.db.models.conversation import Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.calendar import ScheduleRequest
from app.services.conversation_service import ConversationService
from app.services.goal_service import GoalService
from app.services.learning_designer_service import LearningDesignerService
from app.services.scheduling_service import SchedulingService

_START = datetime(2026, 2, 2, tzinfo=UTC)  # Monday


def _design() -> str:
    return json.dumps(
        {
            "title": "Parcours suppression",
            "summary": "Parcours de test.",
            "modules": [
                {
                    "title": "Module",
                    "objectives": ["Objectif"],
                    "prerequisites": [],
                    "activities": [
                        {
                            "title": "Activité 1",
                            "activity_type": "reading",
                            "estimated_minutes": 30,
                            "objectives": ["Lire"],
                            "strategy_tags": [],
                            "resource_id": None,
                        },
                        {
                            "title": "Activité 2",
                            "activity_type": "practice",
                            "estimated_minutes": 30,
                            "objectives": ["Pratiquer"],
                            "strategy_tags": [],
                            "resource_id": None,
                        },
                    ],
                }
            ],
        },
        ensure_ascii=False,
    )


async def test_deleting_a_conversation_removes_its_messages(session, user):
    conversations = ConversationRepository(session, user.id)
    conversation = await conversations.ensure("thread-to-delete")
    await conversations.add_message(conversation, "bonjour")
    await session.commit()

    await ConversationService(session, user.id).delete("thread-to-delete")

    assert await conversations.get_by_thread("thread-to-delete") is None
    remaining = await session.scalar(
        select(func.count())
        .select_from(Message)
        .where(Message.conversation_id == conversation.id)
    )
    assert remaining == 0


async def test_deleting_a_goal_removes_roadmaps_and_scheduled_sessions(
    session, user, fake_model
):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(goals.new(domain="learning", title="Objectif"))
    await session.commit()

    designer = LearningDesignerService(
        session, user.id, model=fake_model(_design())
    )
    roadmap = await designer.generate(goal.id)
    await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=roadmap.id, start_date=_START, days=2)
    )

    events = await session.scalar(
        select(func.count()).select_from(CalendarEvent)
    )
    assert events == 2

    await GoalService(session, user.id).delete(goal.id)

    assert await RoadmapRepository(session, user.id).list_for_goal(goal.id) == []
    assert await session.scalar(select(func.count()).select_from(CalendarEvent)) == 0


async def test_deleting_a_roadmap_keeps_other_roadmaps(session, user, fake_model):
    goals = GoalRepository(session, user.id)
    goal = await goals.add(goals.new(domain="learning", title="Objectif"))
    await session.commit()

    designer = LearningDesignerService(
        session, user.id, model=fake_model(_design())
    )
    first = await designer.generate(goal.id)
    second = await designer.generate(goal.id)
    await SchedulingService(session, user.id).schedule(
        ScheduleRequest(roadmap_id=first.id, start_date=_START, days=2)
    )

    await designer.delete(first.id)

    roadmaps = RoadmapRepository(session, user.id)
    assert await roadmaps.get(first.id) is None
    assert await roadmaps.get(second.id) is not None
    assert await session.scalar(select(func.count()).select_from(CalendarEvent)) == 0
