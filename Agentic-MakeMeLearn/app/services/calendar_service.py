"""Calendar reads and manual event insertion."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.db.enums import EventKind
from app.db.models.calendar_event import CalendarEvent
from app.repositories.activity_repository import ActivityRepository
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendar import (
    CalendarEventCreate,
    CalendarEventRead,
    ScheduleRevisionRead,
)
from app.schemas.learning import ActivityRead, ActivityResource


class CalendarService:
    def __init__(self, session: AsyncSession, user_id: str) -> None:
        self.session = session
        self.user_id = user_id
        self.calendar = CalendarRepository(session, user_id)
        self.activities = ActivityRepository(session, user_id)

    async def create(
        self,
        payload: CalendarEventCreate,
        *,
        last_synced_at: datetime | None = None,
    ) -> CalendarEventRead:
        if payload.end_at <= payload.start_at:
            raise ValidationError("end_at must be after start_at")
        event = await self.calendar.add(
            self.calendar.new(
                activity_id=payload.activity_id,
                title=payload.title,
                start_at=payload.start_at,
                end_at=payload.end_at,
                timezone=payload.timezone,
                recurrence_rule=payload.recurrence_rule,
                kind=payload.kind,
                status=payload.status,
                source=payload.source,
                external_id=payload.external_id,
                last_synced_at=last_synced_at,
            )
        )
        await self.session.commit()
        return (await self._read_events([event]))[0]

    async def list_between(
        self, start: datetime, end: datetime
    ) -> list[CalendarEventRead]:
        if end <= start:
            raise ValidationError("end must be after start")
        return await self._read_events(
            await self.calendar.list_between(start, end)
        )

    async def list_revisions(self) -> list[ScheduleRevisionRead]:
        return [
            ScheduleRevisionRead.model_validate(revision)
            for revision in await self.calendar.revisions.list(
                limit=100,
                order_by=self.calendar.revisions.model.created_at.desc(),
            )
        ]

    async def get_event(self, event_id: str) -> CalendarEventRead:
        event = await self.calendar.get(event_id)
        if event is None:
            raise NotFoundError("Calendar event not found")
        return (await self._read_events([event]))[0]

    async def _read_events(
        self, events: list[CalendarEvent]
    ) -> list[CalendarEventRead]:
        activity_ids = {
            event.activity_id
            for event in events
            if event.activity_id is not None
        }
        activities = await self.activities.list_by_ids(activity_ids)
        activities_by_id = {activity.id: activity for activity in activities}
        results: list[CalendarEventRead] = []
        for event in events:
            activity = activities_by_id.get(event.activity_id)
            activity_read = (
                ActivityRead.model_validate(activity)
                if activity is not None
                else None
            )
            if (
                activity_read is not None
                and activity_read.resource_id is not None
                and not any(
                    resource.resource_id == activity_read.resource_id
                    for resource in activity_read.resources
                )
            ):
                activity_read.resources.insert(
                    0, ActivityResource(resource_id=activity_read.resource_id)
                )
            results.append(
                CalendarEventRead.model_validate(
                    {
                        "id": event.id,
                        "user_id": event.user_id,
                        "activity_id": event.activity_id,
                        "activity": activity_read,
                        "title": event.title,
                        "start_at": event.start_at,
                        "end_at": event.end_at,
                        "timezone": event.timezone,
                        "recurrence_rule": event.recurrence_rule,
                        "kind": event.kind,
                        "status": event.status,
                        "source": event.source,
                        "external_id": event.external_id,
                        "last_synced_at": event.last_synced_at,
                    }
                )
            )
        return results

    async def count_fixed(self) -> int:
        return len(
            [
                event
                for event in await self.calendar.list_active()
                if event.kind in (EventKind.FIXED, EventKind.LOCKED)
            ]
        )

    async def export_ics(self, start: datetime, end: datetime) -> str:
        """Export user events as ICS text. No external call is made."""
        if end <= start:
            raise ValidationError("end must be after start")
        events = await self.calendar.list_between(start, end)
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//MakeMeLearn//Calendar//EN",
            "CALSCALE:GREGORIAN",
        ]
        for event in events:
            uid = event.external_id or f"{event.id}@makemelearn.local"
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:{_ics_escape(uid)}",
                    f"DTSTAMP:{_ics_dt(utcnow_aware())}",
                    f"DTSTART:{_ics_dt(event.start_at)}",
                    f"DTEND:{_ics_dt(event.end_at)}",
                    f"SUMMARY:{_ics_escape(event.title)}",
                    f"X-MAKEMELEARN-KIND:{event.kind.value}",
                    f"X-MAKEMELEARN-SOURCE:{event.source.value}",
                    f"X-MAKEMELEARN-TZ:{_ics_escape(event.timezone)}",
                    "END:VEVENT",
                ]
            )
        lines.append("END:VCALENDAR")
        return "\r\n".join(lines) + "\r\n"

    async def import_ics(self, content: str) -> dict[str, int]:
        """Import ICS content as IMPORT events. No external call is made."""
        created = updated = skipped = 0
        for item in _parse_ics(content):
            uid = str(item.get("uid") or f"import-{uuid4()}@makemelearn.local")
            summary = str(item.get("summary") or "Imported event")
            start = item.get("dtstart")
            end = item.get("dtend")
            if not isinstance(start, datetime) or not isinstance(end, datetime):
                skipped += 1
                continue
            if end <= start:
                skipped += 1
                continue
            tz = str(item.get("tz") or "UTC")
            existing = await self.calendar.get_by_external_id(uid)
            if existing is None:
                await self.calendar.add(
                    self.calendar.new(
                        activity_id=None,
                        title=summary,
                        start_at=start,
                        end_at=end,
                        timezone=tz,
                        recurrence_rule=None,
                        kind=EventKind.FLEXIBLE,
                        status=_default_status(),
                        source=_import_source(),
                        external_id=uid,
                        last_synced_at=utcnow_aware(),
                    )
                )
                created += 1
            else:
                existing.title = summary
                existing.start_at = start
                existing.end_at = end
                existing.timezone = tz
                existing.last_synced_at = utcnow_aware()
                updated += 1
        await self.session.commit()
        return {"created": created, "updated": updated, "skipped": skipped}


def utcnow_aware() -> datetime:
    return datetime.now(timezone.utc)


def _default_status():
    from app.db.enums import EventStatus

    return EventStatus.SCHEDULED


def _import_source():
    from app.db.enums import EventSource

    return EventSource.IMPORT


def _ics_dt(value: datetime) -> str:
    value = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return value.strftime("%Y%m%dT%H%M%SZ")


def _ics_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _unfold_ics(text: str) -> list[str]:
    raw = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines: list[str] = []
    for line in raw:
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def _parse_ics_dt(value: str) -> datetime | None:
    value = value.strip()
    for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"):
        try:
            parsed = datetime.strptime(value, fmt)
        except ValueError:
            continue
        if value.endswith("Z") or fmt.endswith("Z"):
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.replace(tzinfo=timezone.utc)
    return None


def _parse_ics(content: str) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    for line in _unfold_ics(content):
        if line == "BEGIN:VEVENT":
            current = {}
            continue
        if line == "END:VEVENT":
            if current is not None:
                events.append(current)
            current = None
            continue
        if current is None or ":" not in line:
            continue
        raw_key, value = line.split(":", 1)
        key = raw_key.split(";", 1)[0].upper()
        params = raw_key.split(";")[1:]
        if key == "UID":
            current["uid"] = value.strip()
        elif key == "SUMMARY":
            current["summary"] = (
                value.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")
            )
        elif key == "DTSTART":
            current["dtstart"] = _parse_ics_dt(value)
            for param in params:
                if param.upper().startswith("TZID="):
                    current["tz"] = param.split("=", 1)[1]
        elif key == "DTEND":
            current["dtend"] = _parse_ics_dt(value)
    return events
