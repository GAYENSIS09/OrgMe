from __future__ import annotations

import io
import wave
import zipfile
from uuid import uuid4

import pytest
from docx import Document as DocxDocument
from openpyxl import Workbook
from PIL import Image
from sqlalchemy import func, select

from app.core.exceptions import ModelUnavailableError, ValidationError
from app.db.enums import OutboxStatus, ResourceKind
from app.db.models.outbox import OutboxEvent
from app.db.models.resource import ResourceSegment
from app.services.document_service import DOCUMENT_ANALYZED, DocumentService
from app.services.file_intake import AUDIO, EPUB, HTML, IMAGE, TEXT, VIDEO
from app.services.file_service import FileService
from app.services.multimodal_analyzer import ModelAnalysis
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.resource_service import DOCUMENT_UPLOADED, ResourceService


class FakeAnalyzer:
    """Deterministic stand-in for a frontier model."""

    available = True

    def __init__(self, text: str = "Titre principal\nContenu analysé par le modèle.") -> None:
        self.text = text

    async def analyze(self, fmt, path, *, extension=None) -> ModelAnalysis:
        return ModelAnalysis(text=self.text, metadata={"model": "fake"})

    async def analyze_pdf(self, path) -> ModelAnalysis:
        return await self.analyze("pdf", path)


def make_service(session, user_id, storage, settings) -> FileService:
    return FileService(
        session,
        user_id,
        storage,
        ResourceService(session, user_id),
        max_upload_bytes=settings.max_upload_bytes,
    )


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (12, 8), "blue").save(buffer, format="PNG")
    return buffer.getvalue()


def wav_bytes() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 1600)
    return buffer.getvalue()


def docx_bytes() -> bytes:
    document = DocxDocument()
    document.add_paragraph("CHAPTER 1 Python")
    document.add_paragraph("Les fonctions rendent le code réutilisable.")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def epub_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0"?><container version="1.0"/>',
        )
        archive.writestr(
            "chapter1.xhtml",
            "<html><body><h1>Chapitre 1</h1><p>Lire le chapitre.</p></body></html>",
        )
    return buffer.getvalue()


def xlsx_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Plan"
    sheet.append(["Cours", "Durée"])
    sheet.append(["Python", "3h"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("filename", "data", "media_type", "kind", "format_key"),
    [
        ("notes.txt", b"CHAPTER 1 Python\nLes fonctions sont utiles.", "text/plain", ResourceKind.OTHER, TEXT),
        ("page.html", b"<html><body><h1>Python</h1><p>Apprendre les fonctions.</p></body></html>", "text/html", ResourceKind.WEB, HTML),
        ("course.docx", docx_bytes(), "application/octet-stream", ResourceKind.OTHER, "docx"),
        ("plan.xlsx", xlsx_bytes(), "application/octet-stream", ResourceKind.OTHER, "spreadsheet"),
        ("book.epub", epub_bytes(), "application/epub+zip", ResourceKind.EPUB, EPUB),
    ],
    ids=["txt", "html", "docx", "xlsx", "epub"],
)
async def test_text_formats_are_uploaded_and_analyzed_locally(
    session, user, storage, settings, filename, data, media_type, kind, format_key
):
    service = make_service(session, user.id, storage, settings)
    upload = await service.upload(filename, data, media_type=media_type)

    resource = await ResourceService(session, user.id).get(upload.resource_id)
    assert resource is not None
    assert resource.kind == kind
    assert resource.metadata_["file_format"] == format_key
    assert upload.media_type != "application/pdf"

    events = (
        await session.scalars(select(OutboxEvent).where(OutboxEvent.user_id == user.id))
    ).all()
    assert [event.event_type for event in events] == [DOCUMENT_UPLOADED]

    analysis = await DocumentService(session, user.id, storage).analyze(upload.resource_id)
    assert analysis.file_format == format_key
    assert analysis.analysis_mode == "local"
    assert analysis.extracted_chars > 0
    assert analysis.warnings == []

    segments = (
        await session.scalars(
            select(ResourceSegment).where(
                ResourceSegment.resource_id == upload.resource_id
            )
        )
    ).all()
    assert segments
    assert all(segment.start_page is not None for segment in segments)

    events = (
        await session.scalars(select(OutboxEvent).where(OutboxEvent.user_id == user.id))
    ).all()
    assert {event.event_type for event in events} == {DOCUMENT_UPLOADED, DOCUMENT_ANALYZED}

    repeated = await DocumentService(session, user.id, storage).analyze(upload.resource_id)
    assert repeated == analysis
    count = await session.scalar(select(func.count()).select_from(OutboxEvent))
    assert count == 2


async def test_invalid_signatures_and_unknown_formats_are_rejected(
    session, user, storage, settings
):
    service = make_service(session, user.id, storage, settings)
    with pytest.raises(ValidationError):
        await service.upload("fake.png", b"this is not a png")
    with pytest.raises(ValidationError):
        await service.upload("malware.exe", b"MZ\x90\x00")
    with pytest.raises(ValidationError):
        await service.upload("image.png", png_bytes(), media_type="audio/mpeg")


@pytest.mark.parametrize(
    ("filename", "data", "format_key", "mode", "metadata_field"),
    [
        ("photo.png", png_bytes(), IMAGE, "vision", "width"),
        ("voice.wav", wav_bytes(), AUDIO, "transcription", "duration_seconds"),
        ("clip.mp4", b"\x00\x00\x00\x18ftypmp42", VIDEO, "transcription", "video_container"),
    ],
    ids=["image", "audio", "video"],
)
async def test_media_formats_use_frontier_model_when_available(
    session, user, storage, settings, filename, data, format_key, mode, metadata_field
):
    upload = await make_service(session, user.id, storage, settings).upload(filename, data)

    analysis = await DocumentService(
        session, user.id, storage, analyzer=FakeAnalyzer()
    ).analyze(upload.resource_id)

    assert analysis.file_format == format_key
    assert analysis.analysis_mode == mode
    assert analysis.metadata["model_analyzed"] is True
    assert analysis.extracted_chars > 0
    assert analysis.warnings == []

    segment = (
        await session.scalars(
            select(ResourceSegment).where(
                ResourceSegment.resource_id == upload.resource_id
            )
        )
    ).one()
    if mode == "transcription":
        assert segment.start_second == 0
        assert segment.start_page is None
    else:
        assert segment.start_page == 1


async def test_media_without_model_key_fails_explicitly(session, user, storage, settings):
    upload = await make_service(session, user.id, storage, settings).upload(
        "photo.png", png_bytes()
    )

    with pytest.raises(ModelUnavailableError):
        await DocumentService(
            session, user.id, storage, settings=settings
        ).analyze(upload.resource_id)

    events = (
        await session.scalars(select(OutboxEvent).where(OutboxEvent.user_id == user.id))
    ).all()
    assert {event.event_type for event in events} == {DOCUMENT_UPLOADED}


async def test_outbox_dispatcher_analyzes_non_pdf_uploads(session, user, storage, settings):
    upload = await make_service(session, user.id, storage, settings).upload(
        "notes.txt", b"CHAPTER 1 Python\nLes fonctions sont utiles."
    )

    assert await OutboxDispatcher(session, storage).process_all() == 1

    events = (
        await session.scalars(select(OutboxEvent).where(OutboxEvent.user_id == user.id))
    ).all()
    statuses = {event.event_type: event.status for event in events}
    assert statuses == {
        DOCUMENT_UPLOADED: OutboxStatus.PROCESSED,
        DOCUMENT_ANALYZED: OutboxStatus.PENDING,
    }

    resource = await ResourceService(session, user.id).get(upload.resource_id)
    assert resource is not None
    assert resource.metadata_["document_analysis"]["file_format"] == TEXT


async def test_duplicate_non_pdf_upload_is_idempotent(session, user, storage, settings):
    service = make_service(session, user.id, storage, settings)
    data = f"notes-{uuid4().hex}".encode()
    first = await service.upload("a.txt", data)
    second = await service.upload("b.txt", data)

    assert second.duplicate is True
    assert second.resource_id == first.resource_id
    assert second.outbox_event_id == first.outbox_event_id
