"""Repository for the transactional outbox."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import OutboxStatus
from app.db.models.outbox import OutboxEvent
from app.repositories.base import UserScopedRepository


class OutboxRepository(UserScopedRepository[OutboxEvent]):
    model = OutboxEvent

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def get_by_idempotency_key(self, key: str) -> OutboxEvent | None:
        result = await self.session.execute(
            self._base_query().where(OutboxEvent.idempotency_key == key)
        )
        return result.scalar_one_or_none()

    async def enqueue(
        self,
        *,
        event_type: str,
        aggregate_type: str,
        aggregate_id: str,
        payload: dict,
        idempotency_key: str,
    ) -> OutboxEvent:
        existing = await self.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing
        return await self.add(
            self.new(
                event_type=event_type,
                aggregate_type=aggregate_type,
                aggregate_id=aggregate_id,
                payload=payload,
                idempotency_key=idempotency_key,
                status=OutboxStatus.PENDING,
                attempts=0,
            )
        )

    async def list_pending(self, *, limit: int = 100) -> list[OutboxEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(OutboxEvent.status == OutboxStatus.PENDING)
            .order_by(OutboxEvent.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_processed(self, event: OutboxEvent) -> OutboxEvent:
        self._assert_owner(event)
        event.status = OutboxStatus.PROCESSED
        event.processed_at = utcnow()
        await self.session.flush()
        return event

    async def mark_failed(self, event: OutboxEvent, *, error: str) -> OutboxEvent:
        self._assert_owner(event)
        event.status = OutboxStatus.FAILED
        event.attempts += 1
        event.payload = {**event.payload, "last_error": error[:1000]}
        await self.session.flush()
        return event

    async def list_by_type(
        self, event_type: str, *, limit: int = 100
    ) -> list[OutboxEvent]:
        result = await self.session.execute(
            self._base_query()
            .where(OutboxEvent.event_type == event_type)
            .order_by(OutboxEvent.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
