"""Persistent reminders executed by workers, not by a running browser tab."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import ReminderChannel, ReminderStatus, sa_enum


class Reminder(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "reminders"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_reminders_user_id_idempotency_key"
        ),
    )

    calendar_event_id: Mapped[str] = mapped_column(
        ForeignKey("calendar_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    offset_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    channel: Mapped[ReminderChannel] = mapped_column(
        sa_enum(ReminderChannel), default=ReminderChannel.IN_APP, nullable=False
    )
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[ReminderStatus] = mapped_column(
        sa_enum(ReminderStatus), default=ReminderStatus.PENDING, nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
