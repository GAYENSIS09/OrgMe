from __future__ import annotations

from typing import Any

import pymupdf
import pytest
from sqlalchemy import select

from app.core.exceptions import ModelAnalysisError
from app.db.models.outbox import OutboxEvent
from app.db.models.resource import ResourceSegment
from app.services.document_service import DOCUMENT_ANALYZED, DocumentService
from app.services.file_service import FileService
from app.services.multimodal_analyzer import ModelAnalysis
from app.services.resource_service import ResourceService


def make_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 90), "CHAPTER 1INTRODUCTION")
    page.insert_text((72, 120), "Python functions and reusable building blocks.")
    return document.tobytes()


def make_scanned_pdf() -> bytes:
    document = pymupdf.open()
    document.new_page()
    return document.tobytes()


class FakeAnalyzer:
    """Deterministic OCR stand-in: no provider or network access."""

    def __init__(self, text: str = "", warnings: list[str] | None = None) -> None:
        self.text = text
        self.warnings = warnings or []
        self.calls: list[str] = []

    async def analyze(self, fmt, path, *, extension=None) -> ModelAnalysis:
        return await self.analyze_pdf(path)

    async def analyze_pdf(self, path) -> ModelAnalysis:
        self.calls.append(str(path))
        metadata: dict[str, Any] = {"model": "fake"}
        return ModelAnalysis(text=self.text, warnings=self.warnings, metadata=metadata)


async def test_document_analysis_creates_segments_and_event(session, user, storage, settings):
    data = make_pdf()
    file_service = FileService(
        session,
        user.id,
        storage,
        ResourceService(session, user.id),
        max_upload_bytes=settings.max_upload_bytes,
    )
    upload = await file_service.upload_pdf("course.pdf", data)

    analysis = await DocumentService(session, user.id, storage).analyze(
        upload.resource_id
    )

    assert analysis.page_count == 1
    assert analysis.extracted_chars > 0
    assert analysis.segments_created == 1
    assert analysis.headings

    segments = (
        await session.scalars(
            select(ResourceSegment).where(
                ResourceSegment.resource_id == upload.resource_id
            )
        )
    ).all()
    assert len(segments) == 1
    assert segments[0].start_page == 1
    assert segments[0].end_page == 1

    events = (
        await session.scalars(
            select(OutboxEvent).where(OutboxEvent.user_id == user.id)
        )
    ).all()
    assert {event.event_type for event in events} == {
        "DOCUMENT_UPLOADED",
        DOCUMENT_ANALYZED,
    }

    repeated = await DocumentService(session, user.id, storage).analyze(
        upload.resource_id
    )
    assert repeated == analysis
    assert len((await session.scalars(select(ResourceSegment))).all()) == 1


async def test_scanned_pdf_uses_vision_ocr_without_network(session, user, storage, settings):
    upload = await FileService(
        session,
        user.id,
        storage,
        ResourceService(session, user.id),
        max_upload_bytes=settings.max_upload_bytes,
    ).upload_pdf("scan.pdf", make_scanned_pdf())
    analyzer = FakeAnalyzer(
        text="CHAPTER 1\nContenu retranscrit depuis le scan."
    )

    analysis = await DocumentService(
        session, user.id, storage, analyzer=analyzer
    ).analyze(upload.resource_id)

    assert len(analyzer.calls) == 1
    assert analysis.analysis_mode == "vision"
    assert analysis.extracted_chars > 0
    assert analysis.headings
    assert analysis.metadata["model_analyzed"] is True
    assert analysis.metadata["model"] == "fake"
    assert analysis.segments_created == 1


async def test_scanned_pdf_without_model_text_fails_explicitly(
    session, user, storage, settings
):
    upload = await FileService(
        session,
        user.id,
        storage,
        ResourceService(session, user.id),
        max_upload_bytes=settings.max_upload_bytes,
    ).upload_pdf("scan.pdf", make_scanned_pdf())
    analyzer = FakeAnalyzer(warnings=["Analyse de contenu indisponible hors ligne."])

    with pytest.raises(ModelAnalysisError, match="aucun texte exploitable"):
        await DocumentService(
            session, user.id, storage, analyzer=analyzer
        ).analyze(upload.resource_id)

    assert len(analyzer.calls) == 1
