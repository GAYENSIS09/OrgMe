from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pymupdf
from sqlalchemy import select

from app.db.enums import OutboxStatus, ReminderStatus
from app.db.models.notification import Notification
from app.db.models.outbox import OutboxEvent
from app.db.models.reminder import Reminder
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.reminder_repository import ReminderRepository
from app.services.file_service import FileService
from app.services.notification_service import NotificationService
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.resource_service import ResourceService


def make_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 90), "OUTBOX CHAPTER")
    return document.tobytes()


async def test_outbox_dispatcher_processes_upload_once(session, user, storage, settings):
    await FileService(
        session,
        user.id,
        storage,
        ResourceService(session, user.id),
        max_upload_bytes=settings.max_upload_bytes,
    ).upload_pdf("outbox.pdf", make_pdf())

    dispatcher = OutboxDispatcher(session, storage)
    assert await dispatcher.process_all() == 1

    events = (
        await session.scalars(
            select(OutboxEvent).where(OutboxEvent.user_id == user.id)
        )
    ).all()
    statuses = {event.event_type: event.status for event in events}
    assert statuses["DOCUMENT_UPLOADED"] == OutboxStatus.PROCESSED
    assert statuses["DOCUMENT_ANALYZED"] == OutboxStatus.PENDING

    assert await dispatcher.process_all() == 0


async def test_due_reminders_and_motivation_create_notifications(
    session, user, fake_model
):
    preferences = PreferenceRepository(session, user.id)
    await preferences.upsert(
        language="fr",
        tone="encourageant",
        motivation_opt_in=True,
        motivation_frequency_per_week=2,
    )
    calendar = CalendarRepository(session, user.id)
    start = datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc)
    event = await calendar.add(
        calendar.new(
            activity_id=None,
            title="Séance planifiée",
            start_at=start,
            end_at=start + timedelta(minutes=30),
            timezone="UTC",
            kind="flexible",
            status="scheduled",
            source="agent",
        )
    )
    reminders = ReminderRepository(session, user.id)
    await reminders.create_once(
        calendar_event_id=event.id,
        offset_minutes=15,
        channel="in_app",
        next_due_at=start - timedelta(minutes=15),
        idempotency_key=f"reminder:{event.id}:15",
    )
    await session.commit()

    service = NotificationService(
        session,
        user.id,
        model=fake_model("Message de motivation généré par le modèle"),
    )
    assert await service.send_due_reminders(now=start) == 1
    assert await service.send_due_reminders(now=start) == 0

    reminder = (
        await session.scalars(select(Reminder).where(Reminder.user_id == user.id))
    ).one()
    assert reminder.status == ReminderStatus.SENT

    assert await service.send_motivation(user.id) is True
    assert await service.send_motivation(user.id) is False
    notifications = (
        await session.scalars(
            select(Notification).where(Notification.user_id == user.id)
        )
    ).all()
    assert {item.kind for item in notifications} == {"reminder", "motivation"}
    motivation = next(item for item in notifications if item.kind == "motivation")
    assert motivation.payload["message"] == (
        "Message de motivation généré par le modèle"
    )
