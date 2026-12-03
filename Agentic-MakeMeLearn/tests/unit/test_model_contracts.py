from __future__ import annotations

from app.db.enums import GoalDomain
from app.db.models.activity import Activity
from app.db.models.calendar_event import CalendarEvent
from app.db.models.schedule_revision import ScheduleRevision


def test_goal_domain_supports_all_assistance_areas():
    assert [member.value for member in GoalDomain] == [
        "learning",
        "career",
        "project",
        "life",
        "habit",
    ]


def test_activity_and_calendar_event_are_distinct():
    activity_columns = Activity.__table__.c
    event_columns = CalendarEvent.__table__.c

    assert "estimated_minutes" in activity_columns
    assert "start_at" not in activity_columns
    assert "start_at" in event_columns
    assert "end_at" in event_columns
    assert "activity_id" in event_columns
    assert "kind" in event_columns


def test_schedule_revision_is_part_of_the_initial_schema():
    assert ScheduleRevision.__tablename__ == "schedule_revisions"
    assert "snapshot" in ScheduleRevision.__table__.c
    assert "parent_id" in ScheduleRevision.__table__.c
