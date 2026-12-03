from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.core.exceptions import NotFoundError, ValidationError
from app.db.models.outbox import OutboxEvent
from app.db.models.roadmap import Roadmap
from app.services.file_service import FileService
from app.services.resource_service import (
    DOCUMENT_UPLOADED,
    ResourceService,
)


def make_file_service(session, user_id, storage, settings) -> FileService:
    return FileService(
        session,
        user_id,
        storage,
        ResourceService(session, user_id),
        max_upload_bytes=settings.max_upload_bytes,
    )


async def test_pdf_upload_creates_resource_and_outbox_only(session, user, storage, settings):
    data = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
    service = make_file_service(session, user.id, storage, settings)

    result = await service.upload_pdf("python-course.pdf", data)

    assert result.resource_id
    assert result.media_type == "application/pdf"
    assert result.duplicate is False
    assert result.size_bytes == len(data)

    stored = await service.open_resource(result.resource_id)
    assert stored.read_bytes() == data
    assert stored.is_relative_to(storage.user_dir(user.id))

    events = (
        await session.scalars(
            select(OutboxEvent).where(OutboxEvent.user_id == user.id)
        )
    ).all()
    assert len(events) == 1
    assert events[0].event_type == DOCUMENT_UPLOADED
    assert events[0].aggregate_id == result.resource_id
    assert events[0].payload["stored_path"] == result.stored_path

    roadmap_count = await session.scalar(select(func.count()).select_from(Roadmap))
    assert roadmap_count == 0


async def test_duplicate_upload_is_idempotent(session, user, storage, settings):
    data = b"%PDF-1.4\nsame content\n%%EOF\n"
    service = make_file_service(session, user.id, storage, settings)

    first = await service.upload_pdf("course.pdf", data)
    second = await service.upload_pdf("course-renamed.pdf", data)

    assert second.duplicate is True
    assert second.resource_id == first.resource_id
    assert second.outbox_event_id == first.outbox_event_id

    event_count = await session.scalar(
        select(func.count()).select_from(OutboxEvent)
    )
    assert event_count == 1


async def test_non_pdf_and_empty_uploads_are_rejected(session, user, storage, settings):
    service = make_file_service(session, user.id, storage, settings)

    with pytest.raises(ValidationError):
        await service.upload_pdf("notes.txt", b"hello")
    with pytest.raises(ValidationError):
        await service.upload_pdf("empty.pdf", b"")


async def test_resource_cannot_be_opened_by_another_user(session, user, storage, settings):
    result = await make_file_service(
        session, user.id, storage, settings
    ).upload_pdf("private.pdf", b"%PDF-1.4 private")

    other_service = make_file_service(session, "another-user", storage, settings)
    with pytest.raises(NotFoundError):
        await other_service.open_resource(result.resource_id)
