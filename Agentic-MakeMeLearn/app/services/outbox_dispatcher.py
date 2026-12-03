"""Transactional outbox dispatcher used by workers.

A worker must convert every handler failure into a persisted failure record,
so the deliberately broad catch below is part of the outbox contract.
"""

# pylint: disable=broad-exception-caught

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.backends.factory import build_storage_backend
from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import get_settings
from app.repositories.notification_repository import NotificationRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.queues import OutboxQueueRepository
from app.services.document_service import DocumentService

DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED"
ROADMAP_CREATED = "ROADMAP_CREATED"
SCHEDULE_REVISED = "SCHEDULE_REVISED"
ACTIVITY_COMPLETED = "ACTIVITY_COMPLETED"
NOTE_ADDED = "NOTE_ADDED"

_NOTIFICATION_EVENTS = {
    ROADMAP_CREATED,
    SCHEDULE_REVISED,
    ACTIVITY_COMPLETED,
    NOTE_ADDED,
}
_HANDLED_EVENTS = {DOCUMENT_UPLOADED, *_NOTIFICATION_EVENTS}


class OutboxDispatcher:
    """Dispatch persisted events exactly once, in their owning user's scope."""

    def __init__(
        self, session: AsyncSession, storage: FilesystemBackend | None = None
    ) -> None:
        self.session = session
        self.storage = storage
        self.queue = OutboxQueueRepository(session)

    async def process_all(self, *, limit: int = 100) -> int:
        """Process up to ``limit`` pending events and return the success count."""

        processed = 0
        for event in await self.queue.list_pending(limit=limit):
            if await self.process(event.id):
                processed += 1
        return processed

    async def process(self, event_id: str) -> bool:
        """Handle one event in its user's scope, recording failures on the row."""

        event = await self.queue.get(event_id)
        if event is None or event.event_type not in _HANDLED_EVENTS:
            return False

        repository = OutboxRepository(self.session, event.user_id)
        try:
            if event.event_type == DOCUMENT_UPLOADED:
                storage = self.storage or build_storage_backend(get_settings())
                service = DocumentService(self.session, event.user_id, storage)
                await service.analyze(str(event.payload["resource_id"]))
            elif event.event_type in _NOTIFICATION_EVENTS:
                notifications = NotificationRepository(self.session, event.user_id)
                await notifications.create_once(
                    kind=event.event_type.lower(),
                    payload=dict(event.payload),
                    idempotency_key=f"{event.event_type.lower()}:{event.id}",
                )
            await repository.mark_processed(event)
            await self.session.commit()
            return True
        except Exception as exc:  # noqa: BLE001 - workers must record failures
            await self.session.rollback()
            await repository.mark_failed(event, error=str(exc))
            await self.session.commit()
            return False
