"""Schemas for user-owned long-term memory."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

_MEMORY_KINDS = {"fact", "preference", "summary", "lesson", "reflection"}


class MemoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = "fact"
    content: str = Field(min_length=1, max_length=8000)
    source_type: str | None = None
    source_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    importance: int = Field(default=1, ge=1, le=5)


class MemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    kind: str
    content: str
    source_type: str | None
    source_id: str | None
    tags: list
    importance: int
    created_at: datetime
    updated_at: datetime


__all__ = ["MemoryCreate", "MemoryRead", "_MEMORY_KINDS"]
