"""Repository for notifications."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.models.notification import Notification
from app.repositories.base import UserScopedRepository


class NotificationRepository(UserScopedRepository[Notification]):
    model = Notification

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def get_by_idempotency_key(self, key: str) -> Notification | None:
        result = await self.session.execute(
            self._base_query().where(Notification.idempotency_key == key)
        )
        return result.scalar_one_or_none()

    async def create_once(
        self, *, kind: str, payload: dict, idempotency_key: str
    ) -> Notification:
        existing = await self.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing
        return await self.add(
            self.new(
                kind=kind,
                payload=payload,
                idempotency_key=idempotency_key,
                read_at=None,
            )
        )

    async def list_unread(self, *, limit: int = 100) -> list[Notification]:
        result = await self.session.execute(
            select(Notification)
            .where(Notification.user_id == self.user_id)
            .where(Notification.read_at.is_(None))
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_recent(self, *, limit: int = 100) -> list[Notification]:
        result = await self.session.execute(
            self._base_query().order_by(Notification.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def count_unread(self) -> int:
        result = await self.session.execute(
            select(Notification.id)
            .where(Notification.user_id == self.user_id)
            .where(Notification.read_at.is_(None))
        )
        return len(list(result.scalars().all()))

    async def latest_by_kind(self, kind: str) -> Notification | None:
        result = await self.session.execute(
            select(Notification)
            .where(Notification.user_id == self.user_id)
            .where(Notification.kind == kind)
            .order_by(Notification.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def mark_read(self, notification: Notification) -> Notification:
        self._assert_owner(notification)
        notification.read_at = utcnow()
        await self.session.flush()
        return notification
