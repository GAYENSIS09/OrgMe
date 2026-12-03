"""Learning design and roadmap schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import AnyHttpUrl, Field, model_validator

from app.db.enums import ActivityStatus, RoadmapStatus
from app.schemas.common import ORMModel


class ActivityResource(ORMModel):
    """Optional resource attached to an activity, either from the library or a URL."""

    resource_id: str | None = None
    title: str | None = Field(default=None, max_length=500)
    kind: str | None = Field(default=None, max_length=80)
    url: AnyHttpUrl | None = None
    description: str | None = None
    rationale: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _require_reference(self) -> ActivityResource:
        if self.resource_id is None and self.url is None:
            raise ValueError("A resource must include resource_id or url")
        return self


class ActivityPlan(ORMModel):
    title: str = Field(min_length=1, max_length=300)
    activity_type: str = Field(default="reading", min_length=1, max_length=80)
    estimated_minutes: int = Field(default=30, ge=5, le=480)
    objectives: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)
    strategy_tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    resources: list[ActivityResource] = Field(default_factory=list)
    # Kept for compatibility with existing generated designs and clients.
    resource_id: str | None = None


class ModulePlan(ORMModel):
    title: str = Field(min_length=1, max_length=300)
    objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    activities: list[ActivityPlan] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)


class LearningDesign(ORMModel):
    title: str = Field(min_length=1, max_length=300)
    summary: str = ""
    modules: list[ModulePlan] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)


class RoadmapGenerateRequest(ORMModel):
    goal_id: str
    source_resource_id: str | None = None
    extra_context: list[str] = Field(default_factory=list)


class ActivityCompletion(ORMModel):
    note: str | None = None


class ActivityRead(ORMModel):
    id: str
    module_id: str
    title: str
    activity_type: str
    estimated_minutes: int
    status: ActivityStatus
    depends_on: list[str]
    strategy_tags: list[str]
    objectives: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    resources: list[ActivityResource] = Field(default_factory=list)
    resource_id: str | None = None


class ModuleRead(ORMModel):
    id: str
    roadmap_id: str
    position: int
    title: str
    objectives: list[str]
    prerequisites: list[str]
    attributes: dict[str, Any] = Field(default_factory=dict)
    activities: list[ActivityRead] = Field(default_factory=list)


class RoadmapRead(ORMModel):
    id: str
    user_id: str
    goal_id: str
    title: str
    version: int
    status: RoadmapStatus
    attributes: dict[str, Any] = Field(default_factory=dict)
    source_resource_id: str | None
    created_by_run_id: str | None
    modules: list[ModuleRead] = Field(default_factory=list)


class RoadmapSummary(ORMModel):
    """Lightweight roadmap row used to list paths without loading modules."""

    id: str
    user_id: str
    goal_id: str
    goal_title: str | None = None
    title: str
    version: int
    status: RoadmapStatus
    source_resource_id: str | None = None
    created_by_run_id: str | None = None
    created_at: datetime
