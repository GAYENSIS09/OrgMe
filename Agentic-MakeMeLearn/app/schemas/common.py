"""Shared Pydantic configuration for API schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    """Base model able to serialise SQLAlchemy objects."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")
