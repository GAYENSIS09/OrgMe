"""Goals shared by learning, career, projects, life and habits."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import GoalDomain, GoalStatus, sa_enum


class Goal(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "goals"
    __table_args__ = (
        Index("ix_goals_user_id_domain", "user_id", "domain"),
        Index("ix_goals_user_id_status", "user_id", "status"),
    )

    domain: Mapped[GoalDomain] = mapped_column(
        sa_enum(GoalDomain), default=GoalDomain.LEARNING, nullable=False
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    priority: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    status: Mapped[GoalStatus] = mapped_column(
        sa_enum(GoalStatus), default=GoalStatus.ACTIVE, nullable=False
    )
