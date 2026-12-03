"""User resource library and precise media segments."""

from __future__ import annotations

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import ResourceKind, ResourceSource, sa_enum


class Resource(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "resources"
    __table_args__ = (
        UniqueConstraint("user_id", "sha256", name="uq_resources_user_id_sha256"),
    )

    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    media_type: Mapped[str] = mapped_column(String(120), nullable=False)
    kind: Mapped[ResourceKind] = mapped_column(
        sa_enum(ResourceKind), default=ResourceKind.OTHER, nullable=False
    )
    source: Mapped[ResourceSource] = mapped_column(
        sa_enum(ResourceSource), default=ResourceSource.USER_UPLOAD, nullable=False
    )
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)


class ResourceSegment(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "resource_segments"
    __table_args__ = (
        CheckConstraint(
            "(start_page IS NOT NULL AND end_page IS NOT NULL) OR "
            "(start_second IS NOT NULL AND end_second IS NOT NULL)",
            name="resource_segment_has_range",
        ),
    )

    resource_id: Mapped[str] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(300), nullable=False)
    topic: Mapped[str | None] = mapped_column(String(500), nullable=True)
    start_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_second: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_second: Mapped[int | None] = mapped_column(Integer, nullable=True)
