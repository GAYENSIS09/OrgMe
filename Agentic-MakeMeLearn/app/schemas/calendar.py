"""Calendar, revision and reminder schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.db.enums import EventKind, EventSource, EventStatus
from app.schemas.common import ORMModel
from app.schemas.learning import ActivityRead


class CalendarEventCreate(ORMModel):
    activity_id: str | None = None
    title: str = Field(min_length=1, max_length=300)
    start_at: datetime
    end_at: datetime
    timezone: str = "UTC"
    recurrence_rule: str | None = None
    kind: EventKind = EventKind.FLEXIBLE
    status: EventStatus = EventStatus.SCHEDULED
    source: EventSource = EventSource.AGENT
    external_id: str | None = Field(default=None, max_length=200)


class CalendarEventRead(ORMModel):
    id: str
    user_id: str
    activity_id: str | None
    activity: ActivityRead | None = None
    title: str
    start_at: datetime
    end_at: datetime
    timezone: str
    recurrence_rule: str | None
    kind: EventKind
    status: EventStatus
    source: EventSource
    external_id: str | None = None
    last_synced_at: datetime | None = None


class ScheduleBody(ORMModel):
    """Request body for the path-scoped scheduling endpoint."""

    start_date: datetime
    days: int = Field(default=7, ge=1, le=90)
    preserve_fixed: bool = True


class ScheduleRequest(ORMModel):
    roadmap_id: str
    start_date: datetime
    days: int = Field(default=7, ge=1, le=90)
    preserve_fixed: bool = True


class ScheduleResult(ORMModel):
    roadmap_id: str
    events_created: int
    events_moved: int
    fixed_events_preserved: int
    revision_id: str
    buffers_created: int = 0
    weekly_goal_minutes: int = 300
    weekly_planned_minutes: int = 0
    omitted_activities: list[str] = Field(default_factory=list)


class ScheduleRevisionRead(ORMModel):
    id: str
    user_id: str
    label: str
    snapshot: dict
    parent_id: str | None
    created_by_run_id: str | None
