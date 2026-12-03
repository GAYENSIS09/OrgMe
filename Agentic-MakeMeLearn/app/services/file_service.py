"""Multi-format file upload service.

An upload only stores bytes, creates a ``Resource`` row and writes a single
``DOCUMENT_UPLOADED`` outbox event. Analysis and roadmap generation are later
phases and are never triggered here. The legacy ``upload_pdf`` entry point is
kept for compatibility and now delegates to the generic upload path.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.backends.filesystem_backend import FilesystemBackend
from app.core.exceptions import NotFoundError, ValidationError
from app.schemas.file import UploadResult
from app.services.file_intake import detect_format, media_type_for
from app.services.resource_service import ResourceService

_PDF_MEDIA_TYPES = {"application/pdf", "application/octet-stream"}


class FileService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        storage: FilesystemBackend,
        resources: ResourceService,
        *,
        max_upload_bytes: int,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.storage = storage
        self.resources = resources
        self.max_upload_bytes = max_upload_bytes

    async def upload(
        self,
        filename: str,
        data: bytes,
        *,
        media_type: str | None = None,
    ) -> UploadResult:
        """Store any supported file and register its user-owned resource."""

        fmt = detect_format(filename, data, media_type)
        if len(data) > self.max_upload_bytes:
            raise ValidationError("Uploaded file exceeds the configured size limit")

        digest = hashlib.sha256(data).hexdigest()
        existing = await self.resources.get_by_sha256(digest)
        if existing is not None:
            event = await self.resources.ensure_upload_event(existing)
            await self.session.commit()
            return self._to_result(existing, event.id, duplicate=True)

        suffix = Path(filename or "").suffix.lower().lstrip(".") or fmt.extension
        resource_id = str(uuid4())
        relative_path = f"resources/{digest[:2]}/{resource_id}.{suffix}"
        self.storage.save(self.user_id, relative_path, data)

        resource = await self.resources.register_uploaded(
            original_filename=filename,
            stored_path=relative_path,
            media_type=media_type_for(fmt, suffix),
            size_bytes=len(data),
            sha256=digest,
            resource_id=resource_id,
            kind=fmt.kind,
            metadata={
                "original_filename": filename,
                "file_format": fmt.key,
                "analysis_modality": fmt.modality,
            },
        )
        event = await self.resources.ensure_upload_event(resource)
        await self.session.commit()
        return self._to_result(resource, event.id, duplicate=False)

    async def upload_pdf(
        self,
        filename: str,
        data: bytes,
        *,
        media_type: str = "application/pdf",
    ) -> UploadResult:
        """Backward-compatible PDF-only entry point."""

        if not filename.lower().endswith(".pdf"):
            raise ValidationError("Only PDF files are accepted in this phase")
        if media_type not in _PDF_MEDIA_TYPES:
            raise ValidationError(f"Unsupported media type: {media_type}")
        if not data:
            raise ValidationError("Uploaded file is empty")
        return await self.upload(filename, data, media_type=media_type)

    async def open_resource(self, resource_id: str) -> Path:
        """Return the absolute local path for an in-app viewer."""

        path, _ = await self.open_resource_with_media_type(resource_id)
        return path

    async def open_resource_with_media_type(self, resource_id: str) -> tuple[Path, str]:
        resource = await self.resources.get(resource_id)
        if resource is None:
            raise NotFoundError("Resource not found")
        path = self.storage.resolve(self.user_id, resource.stored_path)
        if not path.is_file():
            raise NotFoundError("Stored file is missing")
        return path, resource.media_type

    @staticmethod
    def _to_result(resource, event_id: str, *, duplicate: bool) -> UploadResult:
        return UploadResult(
            resource_id=resource.id,
            original_filename=resource.original_filename,
            stored_path=resource.stored_path,
            media_type=resource.media_type,
            size_bytes=resource.size_bytes,
            sha256=resource.sha256,
            duplicate=duplicate,
            outbox_event_id=event_id,
        )


__all__ = ["FileService"]
