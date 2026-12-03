"""Agent run records (orchestration itself belongs to a later phase)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import RunStatus, sa_enum


class Run(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "runs"

    conversation_id: Mapped[str | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[RunStatus] = mapped_column(
        sa_enum(RunStatus), default=RunStatus.PENDING, nullable=False
    )
    input_data: Mapped[dict] = mapped_column("input", JSON, default=dict, nullable=False)
    output_data: Mapped[dict] = mapped_column("output", JSON, default=dict, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
