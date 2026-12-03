"""Temporal placement of activities.

``CalendarEvent`` is intentionally separate from ``Activity``: it answers
*when*, never *what*. Fixed university courses and locked slots are preserved
when flexible sessions are reorganised.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import EventKind, EventSource, EventStatus, sa_enum


class CalendarEvent(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "calendar_events"
    __table_args__ = (
        Index("ix_calendar_events_user_id_start_at", "user_id", "start_at"),
        Index("ix_calendar_events_user_id_external_id", "user_id", "external_id"),
    )

    activity_id: Mapped[str | None] = mapped_column(
        ForeignKey("activities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    recurrence_rule: Mapped[str | None] = mapped_column(String(500), nullable=True)
    kind: Mapped[EventKind] = mapped_column(
        sa_enum(EventKind), default=EventKind.FLEXIBLE, nullable=False
    )
    status: Mapped[EventStatus] = mapped_column(
        sa_enum(EventStatus), default=EventStatus.SCHEDULED, nullable=False
    )
    source: Mapped[EventSource] = mapped_column(
        sa_enum(EventSource), default=EventSource.AGENT, nullable=False
    )
    external_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
