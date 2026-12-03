"""Transactional outbox for domain events.

The PDF upload path writes a ``DOCUMENT_UPLOADED`` row here in the same
transaction as the ``Resource`` row. No roadmap is created at upload time.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, JSON, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import OutboxStatus, sa_enum


class OutboxEvent(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "outbox_events"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_outbox_events_user_id_idempotency_key"
        ),
    )

    event_type: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(36), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[OutboxStatus] = mapped_column(
        sa_enum(OutboxStatus), default=OutboxStatus.PENDING, nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
