"""User-authored notes for learning activities."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.repositories.activity_note_repository import ActivityNoteRepository
from app.repositories.activity_repository import ActivityRepository
from app.repositories.outbox_repository import OutboxRepository
from app.schemas.activity_note import ActivityNoteCreate, ActivityNoteRead

NOTE_ADDED = "NOTE_ADDED"


class ActivityNoteService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        activities: ActivityRepository | None = None,
        notes: ActivityNoteRepository | None = None,
        outbox: OutboxRepository | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.activities = activities or ActivityRepository(session, user_id)
        self.notes = notes or ActivityNoteRepository(session, user_id)
        self.outbox = outbox or OutboxRepository(session, user_id)

    async def add_note(
        self, activity_id: str, payload: ActivityNoteCreate
    ) -> ActivityNoteRead:
        activity = await self.activities.get(activity_id)
        if activity is None:
            raise NotFoundError("Activity not found")
        note = await self.notes.add(
            self.notes.new(
                activity_id=activity.id,
                title=payload.title,
                content=payload.content,
                rating=payload.rating,
            )
        )
        await self.outbox.enqueue(
            event_type=NOTE_ADDED,
            aggregate_type="activity_note",
            aggregate_id=note.id,
            payload={"activity_id": activity.id, "rating": payload.rating},
            idempotency_key=f"{NOTE_ADDED.lower()}:{note.id}",
        )
        await self.session.commit()
        return ActivityNoteRead.model_validate(note)

    async def list_notes(self, activity_id: str) -> list[ActivityNoteRead]:
        activity = await self.activities.get(activity_id)
        if activity is None:
            raise NotFoundError("Activity not found")
        return [
            ActivityNoteRead.model_validate(note)
            for note in await self.notes.list_for_activity(activity.id)
        ]
