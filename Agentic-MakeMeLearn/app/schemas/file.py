"""File upload and resource read schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import ResourceKind, ResourceSource
from app.schemas.common import ORMModel


class UploadResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resource_id: str
    original_filename: str
    stored_path: str
    media_type: str
    size_bytes: int
    sha256: str
    duplicate: bool
    outbox_event_id: str


class ResourceRead(ORMModel):
    id: str
    user_id: str
    original_filename: str
    stored_path: str
    media_type: str
    kind: ResourceKind
    source: ResourceSource
    size_bytes: int
    sha256: str
    metadata: dict = Field(default_factory=dict)
    analysis_status: str = "pending"
    analysis_error: str | None = None
    file_format: str | None = None
    analysis_mode: str | None = None
    warnings: list[str] = Field(default_factory=list)
