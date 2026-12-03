"""User preferences shared by every assistance domain."""

from __future__ import annotations

from sqlalchemy import Boolean, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin


class Preference(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "preferences"
    __table_args__ = (UniqueConstraint("user_id", name="uq_preferences_user_id"),)

    language: Mapped[str] = mapped_column(String(16), default="fr", nullable=False)
    tone: Mapped[str] = mapped_column(String(32), default="neutral", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)

    preferred_windows: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    formats: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    quiet_hours: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    weekly_availability: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    min_session_min: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    max_session_min: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    break_after_min: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    break_duration_min: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    weekly_goal_minutes: Mapped[int] = mapped_column(
        Integer, default=300, nullable=False
    )

    reminders_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    motivation_opt_in: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    motivation_frequency_per_week: Mapped[int] = mapped_column(
        Integer, default=2, nullable=False
    )
