"""Repository for agent executions."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import RunStatus
from app.db.models.run import Run
from app.repositories.base import UserScopedRepository


class RunRepository(UserScopedRepository[Run]):
    model = Run

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def create(
        self,
        *,
        agent_name: str,
        conversation_id: str | None,
        input_data: dict,
    ) -> Run:
        run = await self.add(
            self.new(
                agent_name=agent_name,
                conversation_id=conversation_id,
                input_data=input_data,
                output_data={},
                status=RunStatus.PENDING,
            )
        )
        await self.session.flush()
        return run

    async def mark_running(self, run: Run) -> Run:
        self._assert_owner(run)
        run.status = RunStatus.RUNNING
        run.started_at = utcnow()
        await self.session.flush()
        return run

    async def finish(self, run: Run, *, output: dict) -> Run:
        self._assert_owner(run)
        run.status = RunStatus.SUCCEEDED
        run.output_data = output
        run.finished_at = utcnow()
        await self.session.flush()
        return run

    async def fail(self, run: Run, *, error: str) -> Run:
        self._assert_owner(run)
        run.status = RunStatus.FAILED
        run.error = error
        run.finished_at = utcnow()
        await self.session.flush()
        return run

    async def interrupt(self, run: Run, *, pending: dict) -> Run:
        self._assert_owner(run)
        run.status = RunStatus.INTERRUPTED
        run.output_data = pending
        await self.session.flush()
        return run

    async def cancel(self, run: Run) -> Run:
        self._assert_owner(run)
        run.status = RunStatus.CANCELLED
        run.finished_at = utcnow()
        await self.session.flush()
        return run

    async def list_for_conversation(
        self, conversation_id: str, *, limit: int = 100
    ) -> list[Run]:
        result = await self.session.execute(
            self._base_query()
            .where(Run.conversation_id == conversation_id)
            .order_by(Run.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_by_status(self, status: RunStatus, *, limit: int = 100) -> list[Run]:
        result = await self.session.execute(
            select(Run)
            .where(Run.user_id == self.user_id)
            .where(Run.status == status)
            .order_by(Run.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())
