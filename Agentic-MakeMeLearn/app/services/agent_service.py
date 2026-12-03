"""Application-facing agent service."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.registry.registry import agent_registry
from app.agents.runtime.checkpointer import checkpointer_session
from app.agents.runtime.events import run_event_bus
from app.agents.runtime.runner import AgentRequest, AgentRuntime
from app.agents.schemas.config import AgentProfile, RunOutcome
from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.db.enums import RunStatus
from app.db.models.run import Run
from app.models.factory import build_agent_models, build_fallback_middleware
from app.models.routing import ModelRouter
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.resource_repository import ResourceRepository
from app.repositories.run_repository import RunRepository
from app.schemas.approval import ApprovalDecision, ApprovalRead
from app.schemas.conversation import ChatRequest as ConversationChatRequest
from app.schemas.run import RunDetail, RunRead


class AgentService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        storage: FilesystemBackend,
        settings: Settings,
        *,
        model: Any | None = None,
        checkpointer: Any | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.storage = storage
        self.settings = settings
        self.checkpointer = checkpointer
        self.model_override = model is not None
        self.runs = RunRepository(session, user_id)
        self.approvals = ApprovalRepository(session, user_id)
        self.resources = ResourceRepository(session, user_id)
        router = None if model is not None else ModelRouter(settings)
        self.model, _ = build_agent_models(settings, override=model, router=router)
        self.fallback_middleware = build_fallback_middleware(
            settings, override=model, router=router
        )

    def _runtime(self, checkpointer: Any) -> AgentRuntime:
        return AgentRuntime(
            self.session,
            self.user_id,
            self.storage,
            model=self.model,
            checkpointer=checkpointer,
            fallback_middleware=self.fallback_middleware,
            model_override=self.model_override,
        )

    @asynccontextmanager
    async def _saver(self) -> AsyncIterator[Any]:
        """Yield the shared saver, falling back for tests and worker calls."""

        if self.checkpointer is not None:
            yield self.checkpointer
            return
        async with checkpointer_session(self.settings) as saver:
            yield saver

    async def chat(self, payload: ConversationChatRequest) -> RunOutcome:
        context_resource_ids = await self._validate_resource_ids(
            payload.context_resource_ids
        )
        async with self._saver() as saver:
            return await self._runtime(saver).run(
                AgentRequest(
                    thread_id=payload.thread_id,
                    message=payload.message,
                    agent_name=payload.agent_name,
                    context_resource_ids=context_resource_ids,
                )
            )

    async def start_chat(
        self, payload: ConversationChatRequest
    ) -> RunOutcome:
        """Return a run id immediately and finish the agent in the background."""
        context_resource_ids = await self._validate_resource_ids(payload.context_resource_ids)
        request = AgentRequest(
            thread_id=payload.thread_id,
            message=payload.message,
            agent_name=payload.agent_name,
            context_resource_ids=context_resource_ids,
        )
        prepared = await self._runtime(None).prepare(request)
        try:
            # Import lazily so API-only commands do not initialize Celery.
            from app.workers.tasks import execute_agent_run  # pylint: disable=import-outside-toplevel

            execute_agent_run.apply_async(
                kwargs={
                    "user_id": self.user_id,
                    "run_id": prepared.run_id,
                    "conversation_id": prepared.conversation_id,
                    "thread_id": request.thread_id,
                    "message": request.message,
                    "agent_name": request.agent_name,
                    "context_resource_ids": list(request.context_resource_ids),
                    "prior_messages": [list(item) for item in prepared.prior_messages],
                },
                task_id=prepared.run_id,
            )
        except Exception as exc:
            run = await self.runs.get(prepared.run_id)
            if run is not None:
                await self.runs.fail(run, error=f"Queue unavailable: {exc}")
                await self.session.commit()
            await run_event_bus.publish(prepared.run_id, "failed", error="Queue unavailable")
            raise
        return RunOutcome(
            run_id=prepared.run_id,
            thread_id=payload.thread_id,
            status=RunStatus.PENDING,
        )

    async def _validate_resource_ids(self, resource_ids: list[str]) -> tuple[str, ...]:
        if not resource_ids:
            return ()
        seen: set[str] = set()
        resolved: list[str] = []
        for resource_id in resource_ids:
            if resource_id in seen:
                continue
            resource = await self.resources.get(resource_id)
            if resource is None:
                raise NotFoundError(f"Resource not found: {resource_id}")
            seen.add(resource_id)
            resolved.append(resource_id)
        return tuple(resolved)

    async def decide(
        self, approval_id: str, decision: ApprovalDecision
    ) -> RunOutcome:
        approval = await self.approvals.get(approval_id)
        if approval is None:
            raise NotFoundError("Approval not found")
        async with self._saver() as saver:
            return await self._runtime(saver).resume(
                approval.run_id, approval.id, decision
            )

    async def ensure_run(self, run_id: str) -> Any:
        run = await self.runs.get(run_id)
        if run is None:
            raise NotFoundError("Run not found")
        return run

    async def get_run(self, run_id: str) -> RunDetail:
        run = await self.ensure_run(run_id)
        approvals = [
            ApprovalRead.model_validate(item)
            for item in await self.approvals.list_for_run(run.id)
        ]
        data = RunRead.model_validate(run).model_dump()
        data["approvals"] = approvals
        return RunDetail.model_validate(data)

    async def cancel(self, run_id: str) -> RunRead:
        """Cancel a run and notify live subscribers, without deleting history."""

        run = await self.ensure_run(run_id)
        if run.status not in (
            RunStatus.SUCCEEDED,
            RunStatus.FAILED,
            RunStatus.CANCELLED,
        ):
            await self.runs.cancel(run)
            await self.session.commit()
            run_event_bus.cancel_task(run_id)
            await run_event_bus.publish(run_id, "cancelled")
        return RunRead.model_validate(run)

    async def stream_events(self, run_id: str) -> AsyncIterator[str]:
        """Yield SSE frames for one run owned by the authenticated user."""

        async for frame in run_event_bus.stream(run_id):
            yield frame

    async def list_agents(self) -> list[AgentProfile]:
        return agent_registry.list()

    async def list_runs(self, *, limit: int = 100) -> list[RunRead]:
        return [
            RunRead.model_validate(run)
            for run in await self.runs.list(
                limit=limit, order_by=Run.created_at.desc()
            )
        ]

    async def list_approvals(
        self, *, limit: int = 100, run_id: str | None = None
    ) -> list[ApprovalRead]:
        if run_id:
            await self.ensure_run(run_id)
            items = await self.approvals.list_for_run(run_id)
        else:
            items = await self.approvals.list(limit=limit)
        return [ApprovalRead.model_validate(item) for item in items]


__all__ = ["AgentService"]
