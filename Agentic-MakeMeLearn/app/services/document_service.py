"""Multi-format analysis triggered by the ``DOCUMENT_UPLOADED`` outbox event.

Analysis runs only after upload has been committed. Text-based files are read
locally; images, audio and video are handed to the configured frontier model
when a key is available. The service writes extracted units and user-scoped
segments to the existing resource and emits one idempotent ``DOCUMENT_ANALYZED``
event. It never creates a roadmap and never writes SQL directly.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings, get_settings
from app.core.exceptions import ModelAnalysisError, NotFoundError
from app.db.models.resource import Resource
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.resource_repository import ResourceRepository
from app.schemas.document import DocumentAnalysis
from app.services.file_extractors import (
    ExtractionResult,
    extract_local,
    headings_from_text,
    pages_from_text,
)
from app.services.file_intake import PDF, VISION, FileFormat, detect_format, get_format
from app.services.multimodal_analyzer import ModelAnalysis, MultimodalAnalyzer

DOCUMENT_ANALYZED = "DOCUMENT_ANALYZED"
_MAX_SEGMENTS = 200
_SECONDS_PER_UNIT = 300


class DocumentAnalyzer(Protocol):
    """Minimal model interface required by document analysis."""

    async def analyze(
        self, fmt: FileFormat, path: Path, *, extension: str | None = None
    ) -> ModelAnalysis: ...

    async def analyze_pdf(self, path: Path) -> ModelAnalysis: ...


class DocumentService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        storage: FilesystemBackend,
        resources: ResourceRepository | None = None,
        outbox: OutboxRepository | None = None,
        analyzer: DocumentAnalyzer | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.storage = storage
        self.resources = resources or ResourceRepository(session, user_id)
        self.outbox = outbox or OutboxRepository(session, user_id)
        self.analyzer = analyzer or MultimodalAnalyzer(settings or get_settings())

    async def analyze(self, resource_id: str) -> DocumentAnalysis:
        resource = await self.resources.get(resource_id)
        if resource is None:
            raise NotFoundError("Resource not found")

        metadata = dict(resource.metadata_ or {})
        existing = metadata.get("document_analysis")
        if isinstance(existing, dict):
            analysis = DocumentAnalysis.model_validate(existing)
            await self._ensure_event(resource)
            await self.session.commit()
            return analysis

        path = self.storage.resolve(self.user_id, resource.stored_path)
        if not path.is_file():
            raise NotFoundError("Stored document is missing")
        data = path.read_bytes()

        fmt = get_format(metadata.get("file_format"))
        if fmt is None:
            fmt = detect_format(resource.original_filename, data, resource.media_type)

        result = extract_local(fmt, path, data)
        warnings = list(result.warnings)
        mode = result.analysis_mode

        if result.needs_model:
            suffix = (
                Path(resource.original_filename).suffix.lower().lstrip(".")
                or fmt.extension
            )
            model = await self.analyzer.analyze(fmt, path, extension=suffix)
            warnings.extend(model.warnings)
            if not model.text:
                raise ModelAnalysisError(
                    "Le modèle n'a produit aucun texte exploitable pour ce document"
                )
            result.pages = pages_from_text(model.text)
            result.headings = headings_from_text(model.text)
            result.metadata.update(model.metadata)
            result.metadata["model_analyzed"] = True

        if fmt.key == PDF and not any(page.text.strip() for page in result.pages):
            model = await self.analyzer.analyze_pdf(path)
            warnings.extend(model.warnings)
            if not model.text:
                raise ModelAnalysisError(
                    "Le modèle n'a produit aucun texte exploitable pour ce scan PDF"
                )
            result.metadata.update(model.metadata)
            result.pages = pages_from_text(model.text)
            result.headings = headings_from_text(model.text)
            result.metadata["model_analyzed"] = True
            mode = VISION

        created = await self._create_segments(resource, result)
        analysis = DocumentAnalysis(
            page_count=len(result.pages),
            extracted_chars=sum(page.character_count for page in result.pages),
            pages=result.pages,
            headings=result.headings[:50],
            segments_created=created,
            file_format=fmt.key,
            analysis_mode=mode,
            warnings=warnings,
            metadata=result.metadata,
        )

        metadata["document_analysis"] = analysis.model_dump(mode="json")
        metadata["document_processed_at"] = datetime.now(timezone.utc).isoformat()
        await self.resources.update_metadata(resource, metadata)
        await self._ensure_event(resource)
        await self.session.commit()
        return analysis

    async def _create_segments(
        self, resource: Resource, result: ExtractionResult
    ) -> int:
        created = 0
        for page in result.pages:
            if not page.text:
                continue
            topic = next(
                (
                    heading
                    for heading in result.headings
                    if heading.casefold() in page.text.casefold()
                ),
                None,
            )
            if result.range_kind == "second":
                start = (page.page - 1) * _SECONDS_PER_UNIT
                end = start + _SECONDS_PER_UNIT
                if result.duration_seconds is not None:
                    end = min(end, result.duration_seconds)
                if end <= start:
                    end = start + _SECONDS_PER_UNIT
                bounds = {"start_second": start, "end_second": end}
                label = f"Segment {page.page}"
            else:
                bounds = {"start_page": page.page, "end_page": page.page}
                label = f"Page {page.page}"
            await self.resources.add_segment(
                resource_id=resource.id,
                label=label,
                topic=topic,
                **bounds,
            )
            created += 1
            if created >= _MAX_SEGMENTS:
                break
        return created

    async def _ensure_event(self, resource: Resource) -> None:
        analysis = (resource.metadata_ or {}).get("document_analysis") or {}
        await self.outbox.enqueue(
            event_type=DOCUMENT_ANALYZED,
            aggregate_type="resource",
            aggregate_id=resource.id,
            payload={
                "resource_id": resource.id,
                "page_count": analysis.get("page_count", 0),
                "file_format": (resource.metadata_ or {}).get(
                    "file_format", "pdf"
                ),
            },
            idempotency_key=f"{DOCUMENT_ANALYZED.lower()}:{resource.id}",
        )


__all__ = ["DOCUMENT_ANALYZED", "DocumentService"]
