"""Pedagogical activities.

An Activity describes *what* must be done. Its temporal placement lives in
``CalendarEvent``; moving a session must never recreate an activity.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import ActivityStatus, sa_enum


class Activity(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "activities"

    module_id: Mapped[str] = mapped_column(
        ForeignKey("roadmap_modules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    activity_type: Mapped[str] = mapped_column(
        String(80), default="reading", nullable=False
    )
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[ActivityStatus] = mapped_column(
        sa_enum(ActivityStatus), default=ActivityStatus.PLANNED, nullable=False
    )
    depends_on: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    strategy_tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    resources: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    resource_id: Mapped[str | None] = mapped_column(
        ForeignKey("resources.id", ondelete="SET NULL"), nullable=True
    )
