"""External calendar OAuth connections.

Tokens are stored encrypted at rest. The plaintext access/refresh tokens never
leave the service layer and are never serialized in API schemas.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import (
    CalendarConnectionStatus,
    CalendarProvider,
    CalendarSyncDirection,
    sa_enum,
)


class CalendarConnection(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "calendar_connections"
    __table_args__ = (
        UniqueConstraint("user_id", "provider", name="uq_calendar_connections_user_provider"),
    )

    provider: Mapped[CalendarProvider] = mapped_column(
        sa_enum(CalendarProvider), nullable=False
    )
    status: Mapped[CalendarConnectionStatus] = mapped_column(
        sa_enum(CalendarConnectionStatus),
        default=CalendarConnectionStatus.DISCONNECTED,
        nullable=False,
    )
    account_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    calendar_id: Mapped[str | None] = mapped_column(String(320), nullable=True)
    scopes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    sync_direction: Mapped[CalendarSyncDirection] = mapped_column(
        sa_enum(CalendarSyncDirection),
        default=CalendarSyncDirection.BIDIRECTIONAL,
        nullable=False,
    )
    client_id_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    client_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    code_verifier_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    redirect_uri: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    tenant: Mapped[str | None] = mapped_column(String(120), nullable=True)
    access_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    refresh_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    state: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_remote_change_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    sync_cursor: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)