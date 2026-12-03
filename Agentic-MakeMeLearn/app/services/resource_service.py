"""Resource library service.

Uploading a file registers a ``Resource`` and an idempotent
``DOCUMENT_UPLOADED`` outbox row. Analysis and roadmap generation are separate
later phases and are never triggered here.
"""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ResourceKind, ResourceSource
from app.db.models.outbox import OutboxEvent
from app.db.models.resource import Resource
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.resource_repository import ResourceRepository
from app.schemas.file import ResourceRead

DOCUMENT_UPLOADED = "DOCUMENT_UPLOADED"


class ResourceService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        resources: ResourceRepository | None = None,
        outbox: OutboxRepository | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.resources = resources or ResourceRepository(session, user_id)
        self.outbox = outbox or OutboxRepository(session, user_id)

    async def get(self, resource_id: str) -> Resource | None:
        return await self.resources.get(resource_id)

    async def get_by_sha256(self, digest: str) -> Resource | None:
        return await self.resources.get_by_sha256(digest)

    async def list(self, *, limit: int = 100) -> list[Resource]:
        return await self.resources.list(
            limit=limit, order_by=Resource.created_at.desc()
        )

    @staticmethod
    def to_read(resource: Resource) -> ResourceRead:
        metadata = dict(resource.metadata_ or {})
        analysis = metadata.get("document_analysis")
        analysis_status = "pending"
        analysis_error = None
        warnings: list[str] = []
        file_format = metadata.get("file_format")
        analysis_mode = None
        if isinstance(analysis, dict):
            analysis_status = "processed"
            warnings = [str(item) for item in analysis.get("warnings", [])]
            file_format = analysis.get("file_format") or file_format
            analysis_mode = analysis.get("analysis_mode")
            if analysis.get("metadata_only") or warnings:
                # metadata_only is surfaced as warning by analyzer; keep status explicit.
                analysis_status = "processed"
        failure = metadata.get("document_analysis_error")
        if isinstance(failure, str) and failure:
            analysis_status = "failed"
            analysis_error = failure
        return ResourceRead(
            id=resource.id,
            user_id=resource.user_id,
            original_filename=resource.original_filename,
            stored_path=resource.stored_path,
            media_type=resource.media_type,
            kind=resource.kind,
            source=resource.source,
            size_bytes=resource.size_bytes,
            sha256=resource.sha256,
            metadata=metadata,
            analysis_status=analysis_status,
            analysis_error=analysis_error,
            file_format=file_format,
            analysis_mode=analysis_mode,
            warnings=warnings,
        )

    async def register_uploaded(
        self,
        *,
        original_filename: str,
        stored_path: str,
        media_type: str,
        size_bytes: int,
        sha256: str,
        resource_id: str | None = None,
        metadata: dict | None = None,
        kind: ResourceKind = ResourceKind.PDF,
    ) -> Resource:
        return await self.resources.add(
            self.resources.new(
                id=resource_id or str(uuid4()),
                original_filename=original_filename,
                stored_path=stored_path,
                media_type=media_type,
                kind=kind,
                source=ResourceSource.USER_UPLOAD,
                size_bytes=size_bytes,
                sha256=sha256,
                metadata_=metadata or {},
            )
        )

    async def ensure_upload_event(self, resource: Resource) -> OutboxEvent:
        """Enqueue the upload event exactly once per resource."""

        return await self.outbox.enqueue(
            event_type=DOCUMENT_UPLOADED,
            aggregate_type="resource",
            aggregate_id=resource.id,
            payload={
                "resource_id": resource.id,
                "stored_path": resource.stored_path,
                "media_type": resource.media_type,
                "original_filename": resource.original_filename,
            },
            idempotency_key=f"{DOCUMENT_UPLOADED.lower()}:{resource.id}",
        )
