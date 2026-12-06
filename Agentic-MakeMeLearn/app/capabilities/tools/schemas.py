"""Argument contracts for agent tools.

Explicit schemas avoid relying on docstring inference and make tool inputs
stable across model providers.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import GoalDomain


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReadResourceArgs(_Strict):
    resource_id: str | None = None


class AnalyzePdfArgs(_Strict):
    resource_id: str


class GenerateRoadmapArgs(_Strict):
    goal_id: str
    source_resource_id: str | None = None
    extra_context: list[str] = Field(default_factory=list)


class ListGoalsArgs(_Strict):
    pass


class ListRoadmapsArgs(_Strict):
    pass


class CreateGoalArgs(_Strict):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    domain: GoalDomain = GoalDomain.LEARNING
    priority: int = Field(default=5, ge=1, le=10)


class ScheduleRoadmapArgs(_Strict):
    roadmap_id: str
    start_date: str | None = None
    # Required on purpose: the horizon must come from the user's request
    # ("cette semaine" -> 7, "3 semaines" -> 21), never from a hidden default.
    days: int = Field(ge=1, le=90)


class ReadCalendarArgs(_Strict):
    start_date: str
    end_date: str


class CreateEventArgs(_Strict):
    title: str = Field(min_length=1, max_length=300)
    start_at: str
    end_at: str
    kind: str = "fixed"
    # Materialise the same slot on the following days (routines): the app
    # displays plain rows, it does not expand recurrence rules yet.
    repeat_days: int = Field(default=1, ge=1, le=90)
    weekdays_only: bool = False


class CancelEventArgs(_Strict):
    event_id: str


class ResetScheduleArgs(_Strict):
    include_fixed: bool = False


class CreateReminderArgs(_Strict):
    calendar_event_id: str
    offset_minutes: int = Field(default=15, ge=1, le=1440)
    channel: str = "in_app"


class ConfirmActivityArgs(_Strict):
    activity_id: str
    note: str | None = None


class AddNoteArgs(_Strict):
    activity_id: str
    content: str = Field(min_length=1, max_length=5000)
    rating: int | None = Field(default=None, ge=1, le=5)


class RememberArgs(_Strict):
    content: str = Field(min_length=1, max_length=8000)
    kind: str = "fact"
    tags: list[str] = Field(default_factory=list)


class RecallMemoryArgs(_Strict):
    query: str = Field(min_length=1, max_length=200)


class WebSearchArgs(_Strict):
    query: str = Field(min_length=3, max_length=500)
    max_results: int = Field(default=5, ge=1, le=10)
