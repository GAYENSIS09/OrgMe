"""Notification read schemas."""

from __future__ import annotations

from datetime import datetime

from app.schemas.common import ORMModel


class NotificationRead(ORMModel):
    id: str
    user_id: str
    kind: str
    payload: dict
    read_at: datetime | None
    created_at: datetime | None = None
