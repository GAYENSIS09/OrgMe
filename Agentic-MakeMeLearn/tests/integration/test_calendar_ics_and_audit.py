from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.db.base import utcnow
from app.db.enums import EventKind, EventSource, EventStatus
from app.repositories.audit_repository import AuditRepository
from app.schemas.calendar import CalendarEventCreate
from app.services.audit_retention_service import AuditRetentionService
from app.services.calendar_service import CalendarService


async def test_calendar_ics_export_and_import_round_trip(session, user):
    service = CalendarService(session, user.id)
    start = datetime(2026, 5, 1, 9, 0, tzinfo=timezone.utc)
    end = datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc)
    await service.create(
        CalendarEventCreate(
            title="Session API",
            start_at=start,
            end_at=end,
            timezone="UTC",
            kind=EventKind.FLEXIBLE,
            status=EventStatus.SCHEDULED,
            source=EventSource.AGENT,
        )
    )

    ics = await service.export_ics(
        datetime(2026, 5, 1, tzinfo=timezone.utc),
        datetime(2026, 5, 2, tzinfo=timezone.utc),
    )
    assert "BEGIN:VCALENDAR" in ics
    assert "SUMMARY:Session API" in ics

    other = CalendarService(session, user.id)
    imported = await other.import_ics(
        "BEGIN:VCALENDAR\r\n"
        "BEGIN:VEVENT\r\n"
        "UID:external-1@example\r\n"
        "DTSTART:20260502T100000Z\r\n"
        "DTEND:20260502T110000Z\r\n"
        "SUMMARY:Imported\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )
    assert imported == {"created": 1, "updated": 0, "skipped": 0}

    events = await other.list_between(
        datetime(2026, 5, 2, tzinfo=timezone.utc),
        datetime(2026, 5, 3, tzinfo=timezone.utc),
    )
    assert len(events) == 1
    assert events[0].title == "Imported"
    assert events[0].source == EventSource.IMPORT
    assert events[0].external_id == "external-1@example"

    imported_again = await other.import_ics(
        "BEGIN:VCALENDAR\r\n"
        "BEGIN:VEVENT\r\n"
        "UID:external-1@example\r\n"
        "DTSTART:20260502T120000Z\r\n"
        "DTEND:20260502T130000Z\r\n"
        "SUMMARY:Imported updated\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )
    assert imported_again == {"created": 0, "updated": 1, "skipped": 0}


async def test_audit_retention_purges_old_events(session, user, monkeypatch):
    repo = AuditRepository(session, user.id)
    old = repo.new(
        action="old",
        resource_type="test",
        resource_id="1",
        details={},
        at=utcnow() - timedelta(days=120),
    )
    recent = repo.new(
        action="recent",
        resource_type="test",
        resource_id="2",
        details={},
        at=utcnow() - timedelta(days=1),
    )
    await repo.add(old)
    await repo.add(recent)
    await session.commit()

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUDIT_RETENTION_DAYS", "90")
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        deleted = await AuditRetentionService(session).purge_expired()
    finally:
        get_settings.cache_clear()

    assert deleted == 1
    remaining = await repo.list_recent()
    assert [item.action for item in remaining] == ["recent"]
