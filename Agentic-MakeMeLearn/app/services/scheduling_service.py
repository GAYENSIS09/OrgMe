"""Temporal placement of pedagogical activities.

Activities describe *what* to do; this service only decides *when*. Fixed and
locked events are never moved, and every reorganisation writes an immutable
``ScheduleRevision`` before changing calendar rows.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil import parser as date_parser
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.db.base import utcnow
from app.db.enums import EventKind, EventSource, EventStatus, ReminderChannel
from app.db.models.calendar_event import CalendarEvent
from app.repositories.activity_repository import ActivityRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.schemas.calendar import ScheduleRequest, ScheduleResult
from app.schemas.preference import PreferredWindow

SCHEDULE_REVISED = "SCHEDULE_REVISED"
_DEFAULT_WINDOWS = ["09:00-12:00", "18:00-21:00"]
_SLOT_STEP_MIN = 15
_REMINDER_OFFSET_MIN = 15


class SchedulingService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        roadmaps: RoadmapRepository | None = None,
        activities: ActivityRepository | None = None,
        calendar: CalendarRepository | None = None,
        preferences: PreferenceRepository | None = None,
        reminders: ReminderRepository | None = None,
        outbox: OutboxRepository | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.roadmaps = roadmaps or RoadmapRepository(session, user_id)
        self.activities = activities or ActivityRepository(session, user_id)
        self.calendar = calendar or CalendarRepository(session, user_id)
        self.preferences = preferences or PreferenceRepository(session, user_id)
        self.reminders = reminders or ReminderRepository(session, user_id)
        self.outbox = outbox or OutboxRepository(session, user_id)

    async def schedule(
        self, request: ScheduleRequest, *, run_id: str | None = None
    ) -> ScheduleResult:
        roadmap = await self.roadmaps.get(request.roadmap_id)
        if roadmap is None:
            raise NotFoundError("Roadmap not found")

        activities = await self.activities.list_for_roadmap(roadmap.id)
        if not activities:
            raise ValidationError("The roadmap has no activities to schedule")

        existing_events = await self.calendar.list_active()
        fixed_events = [
            event
            for event in existing_events
            if event.kind in (EventKind.FIXED, EventKind.LOCKED)
        ]
        roadmap_activity_ids = {activity.id for activity in activities}

        # Only this roadmap's flexible sessions are re-planned. Everything
        # else (other roadmaps' sessions, fixed routines, imported calendar
        # events) is busy time: ignoring it is what produced overlapping
        # sessions across roadmaps.
        flexible_by_activity: dict[str, CalendarEvent] = {}
        replanned_event_ids: set[str] = set()
        for event in existing_events:
            if (
                event.kind != EventKind.FLEXIBLE
                or event.activity_id not in roadmap_activity_ids
            ):
                continue
            replanned_event_ids.add(event.id)
            if event.activity_id in flexible_by_activity:
                # A previous scheduling run left a duplicate session: cancel
                # it instead of stacking another event on the same slot.
                event.status = EventStatus.CANCELLED
                await self.session.flush()
                continue
            flexible_by_activity[event.activity_id] = event

        external_events = [
            event
            for event in existing_events
            if event.id not in replanned_event_ids
            # Generated breaks are not commitments; they are rebuilt with
            # every schedule run and must not block future sessions.
            and event.kind != EventKind.BUFFER
        ]

        before_snapshot = {
            "roadmap_id": roadmap.id,
            "events": [_event_snapshot(event) for event in existing_events],
        }
        latest = await self.calendar.list_latest_revision()
        revision = await self.calendar.revisions.add(
            self.calendar.revisions.new(
                label=f"schedule:{roadmap.id}:{utcnow().isoformat()}",
                snapshot=before_snapshot,
                parent_id=latest.id if latest else None,
                created_by_run_id=run_id,
            )
        )

        preference = await self.preferences.get_preferences()
        timezone_name = preference.timezone if preference else "UTC"
        local_tz = _timezone(timezone_name)
        min_minutes = preference.min_session_min if preference else 15
        max_minutes = preference.max_session_min if preference else 60
        windows = (
            preference.preferred_windows
            if preference and preference.preferred_windows
            else _DEFAULT_WINDOWS
        )
        quiet_hours = (
            preference.quiet_hours if preference and preference.quiet_hours else {}
        )
        weekly_availability = (
            getattr(preference, "weekly_availability", None) or {}
            if preference
            else {}
        )
        break_after_min = (
            getattr(preference, "break_after_min", 0) or 0 if preference else 0
        )
        break_duration_min = (
            getattr(preference, "break_duration_min", 10) or 10 if preference else 10
        )
        weekly_goal_minutes = (
            getattr(preference, "weekly_goal_minutes", 300) or 300
            if preference
            else 300
        )
        reminders_enabled = preference.reminders_enabled if preference else True

        # Every existing event is preserved, whatever preserve_fixed says:
        # fixed routines and sessions from other roadmaps are commitments.
        occupied = [
            (_as_utc(event.start_at), _as_utc(event.end_at))
            for event in external_events
        ]
        daily_cap = _daily_minutes(
            weekly_goal_minutes, weekly_availability, max_minutes
        )
        events_created = 0
        events_moved = 0
        buffers_created = 0
        weekly_used: dict[tuple[int, int], int] = {}
        omitted: list[str] = []
        scheduled_events: list[CalendarEvent] = []

        # Spread the activities over the requested horizon instead of packing
        # them into the first available days: activity i is not scheduled
        # before its proportional slot. Unavailable days simply push it to the
        # next usable day, so nothing is lost.
        horizon_days = max(1, request.days)
        activity_count = max(1, len(activities))
        earliest_day = {
            activity.id: (index * horizon_days) // activity_count
            for index, activity in enumerate(activities)
        }

        local_start = _local_date(request.start_date, local_tz)
        for day_offset in range(request.days):
            day = local_start + relativedelta(days=day_offset)
            iso_year, iso_week, _ = day.isocalendar()
            week_key = (iso_year, iso_week)
            if weekly_used.get(week_key, 0) >= weekly_goal_minutes:
                continue
            # Spread the weekly goal over the week instead of packing every
            # activity into the first available window.
            daily_used = 0
            if _weekday_key(day) in weekly_availability:
                day_windows = weekly_availability[_weekday_key(day)]
                if not day_windows:
                    continue
            else:
                day_windows = windows
            for window in day_windows:
                bounds = _parse_window(window, day, local_tz)
                if bounds is None:
                    continue
                window_start, window_end = bounds
                cursor = window_start
                while cursor + timedelta(minutes=_SLOT_STEP_MIN) <= window_end:
                    if weekly_used.get(week_key, 0) >= weekly_goal_minutes:
                        break
                    for activity in list(activities):
                        if activity.id in omitted:
                            continue
                        if day_offset < earliest_day.get(activity.id, 0):
                            continue
                        duration = max(
                            min_minutes,
                            min(max_minutes, activity.estimated_minutes),
                        )
                        if daily_used and daily_used + duration > daily_cap:
                            continue
                        end = cursor + timedelta(minutes=duration)
                        if end > window_end:
                            continue
                        if _in_quiet_hours(cursor, end, quiet_hours, local_tz):
                            continue
                        if _overlaps(cursor, end, occupied):
                            continue

                        event = flexible_by_activity.get(activity.id)
                        if event is None:
                            event = await self.calendar.add(
                                self.calendar.new(
                                    activity_id=activity.id,
                                    title=activity.title,
                                    start_at=cursor,
                                    end_at=end,
                                    timezone=timezone_name,
                                    recurrence_rule=None,
                                    kind=EventKind.FLEXIBLE,
                                    status=EventStatus.SCHEDULED,
                                    source=EventSource.AGENT,
                                )
                            )
                            events_created += 1
                        else:
                            event.start_at = cursor
                            event.end_at = end
                            event.title = activity.title
                            event.status = EventStatus.MOVED
                            await self.session.flush()
                            events_moved += 1
                        occupied.append((cursor, end))
                        scheduled_events.append(event)
                        omitted.append(activity.id)
                        weekly_used[week_key] = weekly_used.get(week_key, 0) + duration
                        daily_used += duration
                        cursor = end

                        if break_after_min and duration >= break_after_min:
                            break_end = cursor + timedelta(minutes=break_duration_min)
                            if (
                                break_end <= window_end
                                and not _in_quiet_hours(
                                    cursor, break_end, quiet_hours, local_tz
                                )
                                and not _overlaps(cursor, break_end, occupied)
                            ):
                                await self.calendar.add(
                                    self.calendar.new(
                                        activity_id=None,
                                        title="Pause",
                                        start_at=cursor,
                                        end_at=break_end,
                                        timezone=timezone_name,
                                        recurrence_rule=None,
                                        kind=EventKind.BUFFER,
                                        status=EventStatus.SCHEDULED,
                                        source=EventSource.AGENT,
                                    )
                                )
                                occupied.append((cursor, break_end))
                                buffers_created += 1
                                cursor = break_end
                        break
                    else:
                        cursor += timedelta(minutes=_SLOT_STEP_MIN)

            if len(omitted) == len(activities):
                break

        for event in scheduled_events:
            if not reminders_enabled:
                continue
            await self.reminders.create_once(
                calendar_event_id=event.id,
                offset_minutes=_REMINDER_OFFSET_MIN,
                channel=ReminderChannel.IN_APP.value,
                next_due_at=event.start_at - timedelta(minutes=_REMINDER_OFFSET_MIN),
                idempotency_key=f"reminder:{event.id}:{_REMINDER_OFFSET_MIN}",
            )

        await self.outbox.enqueue(
            event_type=SCHEDULE_REVISED,
            aggregate_type="schedule_revision",
            aggregate_id=revision.id,
            payload={
                "revision_id": revision.id,
                "roadmap_id": roadmap.id,
                "events_created": events_created,
                "events_moved": events_moved,
                "buffers_created": buffers_created,
                "weekly_goal_minutes": weekly_goal_minutes,
                "weekly_planned_minutes": max(weekly_used.values(), default=0),
                "fixed_events_preserved": len(fixed_events),
            },
            idempotency_key=f"{SCHEDULE_REVISED.lower()}:{revision.id}",
        )
        await self.session.commit()

        return ScheduleResult(
            roadmap_id=roadmap.id,
            events_created=events_created,
            events_moved=events_moved,
            buffers_created=buffers_created,
            weekly_goal_minutes=weekly_goal_minutes,
            weekly_planned_minutes=max(weekly_used.values(), default=0),
            fixed_events_preserved=len(fixed_events),
            revision_id=revision.id,
            omitted_activities=[
                activity.id for activity in activities if activity.id not in omitted
            ],
        )


def _daily_minutes(
    weekly_goal: int, availability: dict, max_minutes: int
) -> int:
    """Study minutes per day that spread the weekly goal over the week.

    At least one maximum-size session must fit per day, otherwise a small
    weekly goal would starve every day after the first activity.
    """

    active_days = [
        key for key, windows in (availability or {}).items() if windows
    ]
    divisor = max(1, len(active_days) if active_days else 5)
    return max(max_minutes, weekly_goal // divisor)


def _as_utc(value: datetime) -> datetime:
    """Normalize a timestamp to UTC-aware form."""

    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _event_snapshot(event: CalendarEvent) -> dict:
    return {
        "id": event.id,
        "activity_id": event.activity_id,
        "title": event.title,
        "start_at": event.start_at.isoformat(),
        "end_at": event.end_at.isoformat(),
        "kind": event.kind.value if hasattr(event.kind, "value") else event.kind,
        "status": event.status.value if hasattr(event.status, "value") else event.status,
    }


_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _timezone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
        raise ValidationError(f"Invalid timezone: {name}") from exc


def _local_date(value: datetime, tz: ZoneInfo) -> date:
    """Return the calendar date of an instant in the user's timezone."""

    return _as_utc(value).astimezone(tz).date()


def _weekday_key(day: date) -> str:
    return _WEEKDAYS[day.weekday()]


def _parse_clock(value: object) -> time:
    try:
        return date_parser.parse(str(value).strip()).time()
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValidationError(f"Invalid time value: {value}") from exc


def _window_bounds(
    day: date, start_time: time, end_time: time, tz: ZoneInfo
) -> tuple[datetime, datetime]:
    """Convert a local-time interval to UTC, rolling over midnight if needed."""

    start_local = datetime.combine(day, start_time, tzinfo=tz)
    end_day = day + timedelta(days=1) if end_time <= start_time else day
    end_local = datetime.combine(end_day, end_time, tzinfo=tz)
    return (
        start_local.astimezone(UTC),
        end_local.astimezone(UTC),
    )


def _days_from(value: object) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, str):
        items = value.split(",")
    elif isinstance(value, (list, tuple, set)):
        items = list(value)
    else:
        raise ValidationError(f"Invalid window days: {value}")
    return [str(item).strip().casefold() for item in items if str(item).strip()] or None


def _normalise_window(
    window: str | dict | PreferredWindow,
) -> tuple[object, object, list[str] | None]:
    if isinstance(window, PreferredWindow):
        return window.start, window.end, window.days
    if isinstance(window, dict):
        return window.get("start"), window.get("end"), _days_from(window.get("days"))
    if isinstance(window, str):
        clock, separator, suffix = window.partition("|")
        start_text, dash, end_text = clock.partition("-")
        if not dash:
            raise ValidationError(f"Invalid preferred window: {window}")
        days = _days_from(suffix) if separator else None
        return start_text, end_text, days
    raise ValidationError(f"Invalid preferred window: {window}")


def _parse_window(
    window: str | dict | PreferredWindow,
    day: date,
    tz: ZoneInfo | None = None,
) -> tuple[datetime, datetime] | None:
    """Return UTC bounds for a local day, or ``None`` when days exclude it."""

    tz = tz or ZoneInfo("UTC")
    start_text, end_text, days = _normalise_window(window)
    if days and _weekday_key(day) not in days:
        return None
    try:
        start_time = _parse_clock(start_text)
        end_time = _parse_clock(end_text)
    except ValidationError as exc:
        raise ValidationError(f"Invalid preferred window: {window}") from exc
    return _window_bounds(day, start_time, end_time, tz)


def _in_quiet_hours(
    start: datetime, end: datetime, quiet_hours: dict, tz: ZoneInfo | None = None
) -> bool:
    """Check overlap against quiet hours expressed in the user's timezone."""

    if not quiet_hours:
        return False
    tz = tz or ZoneInfo("UTC")
    try:
        quiet_start = _parse_clock(quiet_hours["start"])
        quiet_end = _parse_clock(quiet_hours["end"])
    except (KeyError, TypeError, ValidationError):
        return False

    local_start = start.astimezone(tz)
    local_end = end.astimezone(tz)
    day = local_start.date()
    while day <= local_end.date():
        quiet_start_utc, quiet_end_utc = _window_bounds(
            day, quiet_start, quiet_end, tz
        )
        if start < quiet_end_utc and end > quiet_start_utc:
            return True
        day += timedelta(days=1)
    return False


def _overlaps(
    start: datetime, end: datetime, occupied: list[tuple[datetime, datetime]]
) -> bool:
    return any(
        start < occupied_end and end > occupied_start
        for occupied_start, occupied_end in occupied
    )
