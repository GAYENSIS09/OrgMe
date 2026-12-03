"""Schemas for user-authored activity notes."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ORMModel


class ActivityNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=300)
    content: str = Field(min_length=1, max_length=5000)
    rating: int | None = Field(default=None, ge=1, le=5)


class ActivityNoteRead(ORMModel):
    id: str
    activity_id: str
    title: str | None = None
    content: str
    rating: int | None
    created_at: datetime
