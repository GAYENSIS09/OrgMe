"""Schemas for external calendar OAuth connections."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.db.enums import (
    CalendarConnectionStatus,
    CalendarProvider,
    CalendarSyncDirection,
)
from app.schemas.common import ORMModel


class CalendarConnectionRead(ORMModel):
    id: str
    user_id: str
    provider: CalendarProvider
    status: CalendarConnectionStatus
    account_email: str | None = None
    calendar_id: str | None = None
    scopes: list[str] = Field(default_factory=list)
    sync_direction: CalendarSyncDirection = CalendarSyncDirection.BIDIRECTIONAL
    redirect_uri: str | None = None
    tenant: str | None = None
    has_client_credentials: bool = False
    token_expires_at: datetime | None = None
    last_synced_at: datetime | None = None
    last_remote_change_at: datetime | None = None
    last_error: str | None = None


class CalendarCredentialsUpsert(ORMModel):
    provider: CalendarProvider
    client_id: str = Field(min_length=1, max_length=500)
    client_secret: str | None = Field(default=None, max_length=500)
    redirect_uri: str | None = Field(default=None, max_length=2000)
    tenant: str | None = Field(default=None, max_length=120)
    sync_direction: CalendarSyncDirection = CalendarSyncDirection.BIDIRECTIONAL


class CalendarConnectRequest(ORMModel):
    provider: CalendarProvider
    redirect_uri: str | None = Field(default=None, max_length=2000)


class CalendarConnectResponse(ORMModel):
    provider: CalendarProvider
    authorization_url: str
    state: str


class CalendarOAuthCallback(ORMModel):
    code: str = Field(min_length=1)
    state: str = Field(min_length=1)
    redirect_uri: str | None = Field(default=None, max_length=2000)


class CalendarSyncResult(ORMModel):
    provider: CalendarProvider
    imported_created: int
    imported_updated: int
    exported_created: int
    exported_updated: int
    deleted_remote: int
    cancelled_local: int
    skipped: int
    conflicts: int = 0
    last_synced_at: datetime | None = None