"""Goal schemas shared by all assistance domains."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.db.enums import GoalDomain, GoalStatus
from app.schemas.common import ORMModel


class GoalCreate(ORMModel):
    domain: GoalDomain = GoalDomain.LEARNING
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    deadline: datetime | None = None
    priority: int = Field(default=5, ge=1, le=10)


class GoalUpdate(ORMModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    # The Android goal editor exposes the domain selector, so accept the
    # same field on PATCH as on create instead of rejecting it as an extra.
    domain: GoalDomain | None = None
    deadline: datetime | None = None
    priority: int | None = Field(default=None, ge=1, le=10)
    status: GoalStatus | None = None


class GoalRead(ORMModel):
    id: str
    user_id: str
    domain: GoalDomain
    title: str
    description: str | None
    deadline: datetime | None
    priority: int
    status: GoalStatus
