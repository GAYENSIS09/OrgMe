from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

import app.services.notification_service as notification_module
from app.services.notification_service import (
    NotificationService,
    motivation_idempotency_key,
    motivation_period_days,
)


class _FakeNotificationRepository:
    def __init__(self) -> None:
        self.by_key: dict[str, SimpleNamespace] = {}
        self.rows: list[SimpleNamespace] = []

    async def create_once(
        self, *, kind: str, payload: dict, idempotency_key: str
    ) -> SimpleNamespace:
        existing = self.by_key.get(idempotency_key)
        if existing is not None:
            return existing
        row = SimpleNamespace(
            kind=kind,
            payload=payload,
            idempotency_key=idempotency_key,
            created_at=notification_module.utcnow(),
        )
        self.by_key[idempotency_key] = row
        self.rows.append(row)
        return row

    async def latest_by_kind(self, kind: str) -> SimpleNamespace | None:
        matching = [row for row in self.rows if row.kind == kind]
        return max(matching, key=lambda row: row.created_at) if matching else None


class _FakePreferenceRepository:
    def __init__(self, preference: SimpleNamespace) -> None:
        self.preference = preference

    async def get_preferences(self) -> SimpleNamespace:
        return self.preference


class _FakeSession:
    async def commit(self) -> None:
        return None


def test_motivation_key_is_scoped_to_the_computed_period():
    start = datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc)

    assert motivation_period_days(2) == 3
    assert motivation_period_days(7) == 1
    assert motivation_idempotency_key("u1", start, 2) == (
        motivation_idempotency_key("u1", start + timedelta(days=1), 2)
    )
    assert motivation_idempotency_key("u1", start, 2) != (
        motivation_idempotency_key("u1", start + timedelta(days=3), 2)
    )


async def test_motivation_can_be_sent_twice_in_a_week(monkeypatch, fake_model):
    clock = {"now": datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc)}
    preference = SimpleNamespace(
        motivation_opt_in=True,
        motivation_frequency_per_week=2,
        language="fr",
        tone="neutral",
    )
    notifications = _FakeNotificationRepository()

    monkeypatch.setattr(notification_module, "utcnow", lambda: clock["now"])
    monkeypatch.setattr(
        notification_module,
        "PreferenceRepository",
        lambda session, user_id: _FakePreferenceRepository(preference),
    )
    monkeypatch.setattr(
        notification_module,
        "NotificationRepository",
        lambda session, user_id: notifications,
    )

    service = NotificationService(
        cast(AsyncSession, _FakeSession()),
        "u1",
        model=fake_model("Message de motivation généré par le modèle"),
    )

    assert await service.send_motivation("u1") is True
    clock["now"] += timedelta(days=1)
    assert await service.send_motivation("u1") is False
    clock["now"] += timedelta(days=2)
    assert await service.send_motivation("u1") is True
    assert len(notifications.rows) == 2
    assert notifications.rows[0].payload["message"] == (
        "Message de motivation généré par le modèle"
    )
