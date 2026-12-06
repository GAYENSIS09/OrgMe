"""Celery tasks delegating all work to user-scoped services."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Coroutine
from datetime import datetime
from typing import Any, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runtime.checkpointer import checkpointer_session
from app.agents.runtime.runner import AgentRequest, PreparedAgentRun
from app.backends.factory import build_storage_backend
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.db.session import dispose_engine, get_session_factory, init_db
from app.schemas.approval import ApprovalDecision
from app.services.agent_service import AgentService
from app.services.audit_retention_service import AuditRetentionService
from app.services.learning_designer_service import LearningDesignerService
from app.services.notification_service import NotificationService
from app.services.outbox_dispatcher import OutboxDispatcher
from app.services.scheduling_service import SchedulingService
from app.workers.celery_app import celery_app
from app.workers.schedules import celery_app as _configured_app  # noqa: F401

T = TypeVar("T")

_WORKER_LOOP: asyncio.AbstractEventLoop | None = None


def _worker_loop() -> asyncio.AbstractEventLoop:
    """Return this worker process's long-lived event loop.

    Recreating a loop for every task leaves module-level cached HTTP clients
    (LangChain/OpenAI/Google) attached to a closed loop: their cleanup then
    fails with "Event loop is closed" and can poison the following task. One
    loop per process keeps those clients valid and their cleanup inside a live
    loop.
    """

    global _WORKER_LOOP  # pylint: disable=global-statement
    loop = _WORKER_LOOP
    if loop is None or loop.is_closed():
        # psycopg's async connection (used by the LangGraph checkpointer) cannot
        # run on the ProactorEventLoop, which is the Windows default. Uvicorn
        # already selects the compatible loop for the API process; Celery's solo
        # pool does not, so do it here before creating the loop.
        if sys.platform == "win32":
            selector_policy = getattr(asyncio, "WindowsSelectorEventLoopPolicy", None)
            if selector_policy is not None:
                asyncio.set_event_loop_policy(selector_policy())
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        _WORKER_LOOP = loop
    return loop


def _drain_pending_tasks(loop: asyncio.AbstractEventLoop) -> None:
    """Cancel leftovers so one task cannot leak background work into the next."""

    pending = [task for task in asyncio.all_tasks(loop) if not task.done()]
    for task in pending:
        task.cancel()
    if pending:
        loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))


def _run(coro: Coroutine[Any, Any, T]) -> T:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Celery tasks must not run inside an active event loop")

    loop = _worker_loop()

    async def run_and_dispose() -> T:
        try:
            return await coro
        finally:
            await dispose_engine()

    try:
        return loop.run_until_complete(run_and_dispose())
    finally:
        _drain_pending_tasks(loop)


async def _session() -> AsyncSession:
    settings = get_settings()
    init_db(settings.database_url)
    return get_session_factory()()


@celery_app.task(name="app.workers.tasks.process_outbox_batch")
def process_outbox_batch(limit: int = 100) -> int:
    """Process a batch of persisted outbox events."""

    async def work() -> int:
        async with await _session() as session:
            return await OutboxDispatcher(session).process_all(limit=limit)

    return _run(work())


@celery_app.task(name="app.workers.tasks.generate_roadmap")
def generate_roadmap(
    goal_id: str,
    user_id: str,
    source_resource_id: str | None = None,
    run_id: str | None = None,
) -> str:
    """Generate a roadmap asynchronously in the owning user's scope."""

    async def work() -> str:
        async with await _session() as session:
            service = LearningDesignerService(session, user_id)
            roadmap = await service.generate(
                goal_id,
                source_resource_id=source_resource_id,
                run_id=run_id,
            )
            return roadmap.id

    return _run(work())


@celery_app.task(name="app.workers.tasks.schedule_roadmap")
def schedule_roadmap(
    roadmap_id: str,
    user_id: str,
    start_date: str,
    days: int = 7,
) -> dict:
    """Rebuild a schedule asynchronously and return its JSON summary."""

    # Imported lazily to keep Celery worker startup light.
    # pylint: disable-next=import-outside-toplevel
    from app.schemas.calendar import ScheduleRequest

    async def work() -> dict:
        async with await _session() as session:
            service = SchedulingService(session, user_id)
            result = await service.schedule(
                ScheduleRequest(
                    roadmap_id=roadmap_id,
                    start_date=datetime.fromisoformat(start_date),
                    days=days,
                )
            )
            return result.model_dump(mode="json")

    return _run(work())


@celery_app.task(name="app.workers.tasks.send_due_reminders")
def send_due_reminders() -> int:
    """Dispatch reminders that became due."""

    async def work() -> int:
        async with await _session() as session:
            return await NotificationService(session).send_due_reminders()

    return _run(work())


@celery_app.task(name="app.workers.tasks.send_motivation")
def send_motivation() -> int:
    """Send scheduled motivation messages to opted-in users."""

    async def work() -> int:
        async with await _session() as session:
            return await NotificationService(session).send_motivation_to_all()

    return _run(work())


@celery_app.task(name="app.workers.tasks.purge_old_audit_events")
def purge_old_audit_events() -> int:
    """Delete audit events older than the configured retention window."""

    async def work() -> int:
        async with await _session() as session:
            return await AuditRetentionService(session).purge_expired()

    return _run(work())


@celery_app.task(name="app.workers.tasks.enqueue_document_analysis")
def enqueue_document_analysis(resource_id: str, user_id: str) -> str:
    """Mark an upload ready for analysis by the outbox worker.

    The upload service already wrote ``DOCUMENT_UPLOADED`` transactionally;
    this task exists for clients that need to trigger a retry explicitly.
    """

    async def work() -> str:
        async with await _session() as session:
            # pylint: disable-next=import-outside-toplevel
            from app.repositories.outbox_repository import OutboxRepository

            event = await OutboxRepository(session, user_id).enqueue(
                event_type="DOCUMENT_UPLOADED",
                aggregate_type="resource",
                aggregate_id=resource_id,
                payload={"resource_id": resource_id, "manual_retry": True},
                idempotency_key=f"document_uploaded:retry:{resource_id}",
            )
            await session.commit()
            return event.id

    return _run(work())


@celery_app.task(
    name="app.workers.tasks.execute_agent_run",
    acks_late=True,
    reject_on_worker_lost=True,
)
def execute_agent_run(
    user_id: str,
    run_id: str,
    conversation_id: str,
    thread_id: str,
    message: str,
    agent_name: str,
    context_resource_ids: list[str],
    prior_messages: list[list[str]],
) -> str:
    """Execute a persisted agent run in a restartable Celery worker."""

    async def work() -> str:
        settings = get_settings()
        async with await _session() as session:
            service = AgentService(
                session, user_id, build_storage_backend(settings), settings
            )
            async with checkpointer_session(settings) as saver:
                request = AgentRequest(
                    thread_id=thread_id,
                    message=message,
                    agent_name=agent_name,
                    context_resource_ids=tuple(context_resource_ids),
                )
                prepared = PreparedAgentRun(
                    run_id=run_id,
                    conversation_id=conversation_id,
                    prior_messages=tuple((item[0], item[1]) for item in prior_messages),
                )
                await service._runtime(saver).execute_prepared(request, prepared)
        return run_id

    return _run(work())


@celery_app.task(
    name="app.workers.tasks.resume_agent_run",
    acks_late=True,
    reject_on_worker_lost=True,
)
def resume_agent_run(
    user_id: str,
    run_id: str,
    approval_id: str,
    approved: bool,
    reason: str | None = None,
) -> str:
    """Resume an interrupted run after a human decision, outside the API."""

    async def work() -> str:
        settings = get_settings()
        async with await _session() as session:
            service = AgentService(
                session, user_id, build_storage_backend(settings), settings
            )
            async with checkpointer_session(settings) as saver:
                try:
                    await service._runtime(saver).resume(
                        run_id,
                        approval_id,
                        ApprovalDecision(approved=approved, reason=reason),
                    )
                except NotFoundError:
                    # A duplicate decision (double tap, retried request) lost
                    # the race: the run is already resumed or terminal.
                    return "skipped"
        return "resumed"

    return _run(work())


__all__ = [
    "celery_app",
    "enqueue_document_analysis",
    "execute_agent_run",
    "generate_roadmap",
    "process_outbox_batch",
    "purge_old_audit_events",
    "resume_agent_run",
    "schedule_roadmap",
    "send_due_reminders",
    "send_motivation",
]
