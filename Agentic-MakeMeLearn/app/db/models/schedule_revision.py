"""Immutable snapshots of a user's schedule.

They make requests such as "restore last week's organisation" possible and let
the agent audit every temporal change it applies.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin


class ScheduleRevision(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "schedule_revisions"

    label: Mapped[str] = mapped_column(String(200), nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    parent_id: Mapped[str | None] = mapped_column(
        ForeignKey("schedule_revisions.id", ondelete="SET NULL"), nullable=True
    )
    created_by_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
