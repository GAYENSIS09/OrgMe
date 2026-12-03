"""Versioned learning paths built from goals and resources."""

from __future__ import annotations

from typing import Any

from sqlalchemy import ForeignKey, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import RoadmapStatus, sa_enum


class Roadmap(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "roadmaps"
    __table_args__ = (
        UniqueConstraint("goal_id", "version", name="uq_roadmaps_goal_id_version"),
    )

    goal_id: Mapped[str] = mapped_column(
        ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[RoadmapStatus] = mapped_column(
        sa_enum(RoadmapStatus), default=RoadmapStatus.DRAFT, nullable=False
    )
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    source_resource_id: Mapped[str | None] = mapped_column(
        ForeignKey("resources.id", ondelete="SET NULL"), nullable=True
    )
    created_by_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class RoadmapModule(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "roadmap_modules"

    roadmap_id: Mapped[str] = mapped_column(
        ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    objectives: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    prerequisites: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
