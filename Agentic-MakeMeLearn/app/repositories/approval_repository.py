"""Repository for human-in-the-loop approval requests."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import ApprovalStatus
from app.db.models.approval import Approval
from app.repositories.base import UserScopedRepository


class ApprovalRepository(UserScopedRepository[Approval]):
    model = Approval

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def create(
        self, run_id: str, tool_name: str, payload: dict
    ) -> Approval:
        return await self.add(
            self.new(
                run_id=run_id,
                tool_name=tool_name,
                payload=payload,
                status=ApprovalStatus.PENDING,
            )
        )

    async def list_pending(self, *, limit: int = 100) -> list[Approval]:
        return await self.list(
            limit=limit,
            order_by=Approval.created_at,
        )

    async def list_for_run(self, run_id: str) -> list[Approval]:
        result = await self.session.execute(
            self._base_query()
            .where(Approval.run_id == run_id)
            .order_by(Approval.created_at)
        )
        return list(result.scalars().all())

    async def decide(
        self, approval: Approval, *, approved: bool, reason: str | None = None
    ) -> Approval:
        self._assert_owner(approval)
        if approval.status != ApprovalStatus.PENDING:
            return approval
        approval.status = (
            ApprovalStatus.APPROVED if approved else ApprovalStatus.REJECTED
        )
        approval.decided_at = utcnow()
        if reason:
            approval.payload = {**approval.payload, "decision_reason": reason}
        await self.session.flush()
        return approval
