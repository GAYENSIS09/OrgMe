"""Academic and professional profile, plus its supporting entities."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin


class UserProfile(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "user_profiles"
    __table_args__ = (UniqueConstraint("user_id", name="uq_user_profiles_user_id"),)

    academic_level: Mapped[str | None] = mapped_column(String(120), nullable=True)
    profession: Mapped[str | None] = mapped_column(String(160), nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )


class UserSkill(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "user_skills"

    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    declared_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    years_experience: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Certification(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "certifications"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(200), nullable=True)
    issued_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    credential_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
