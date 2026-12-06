"""Agent execution runtime.

The runtime owns durable run/approval records and delegates orchestration to a
compiled DeepAgents graph. All user data flows through user-scoped tools and
repositories; the graph itself never touches SQL.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.factory.builder import build_agent
from app.agents.registry.registry import agent_registry
from app.agents.runtime.events import run_event_bus
from app.agents.runtime.interrupts import (
    approval_payload,
    extract_answer,
    extract_interrupts,
)
from app.agents.runtime.resume import build_resume_command
from app.agents.runtime.verification import EvidenceLedger, verify_answer
from app.agents.schemas.config import RunOutcome
from app.backends.filesystem_backend import FilesystemBackend
from app.capabilities.tools.registry import ToolContext, build_tools
from app.core.exceptions import NotFoundError, VerificationError
from app.db.enums import MessageRole, RunStatus
from app.observability import audit_trail, metrics, run_tracer
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.run_repository import RunRepository
from app.schemas.approval import ApprovalDecision, ApprovalRead


_VERIFICATION_CORRECTION = (
    "Vérification échouée : ta réponse précédente affirme avoir réalisé une action "
    "qu'aucun outil n'a exécutée. Exécute réellement l'action avec l'outil approprié, "
    "puis réponds avec le résultat vérifié. Si tu ne peux pas l'exécuter, dis "
    "explicitement que rien n'a été modifié. N'affirme jamais une action non exécutée."
)


@dataclass(frozen=True)
class AgentRequest:
    """Input for one agent run in a conversation thread."""

    thread_id: str
    message: str
    agent_name: str = "general"
    context_resource_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class PreparedAgentRun:
    """Persisted run metadata needed to execute work after the HTTP response."""

    run_id: str
    conversation_id: str
    prior_messages: tuple[tuple[str, str], ...]


class AgentRuntime:  # pylint: disable=too-many-instance-attributes
    """Owns run persistence and orchestrates a DeepAgents graph."""

    # Session, identity, storage, model, checkpointer and optional fallback
    # middleware are kept explicit instead of hidden in a mutable context.
    # pylint: disable-next=too-many-arguments
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        storage: FilesystemBackend,
        *,
        model: Any,
        checkpointer: Any,
        fallback_middleware: Any | None = None,
        model_override: bool = True,
        summary_model: Any | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.storage = storage
        self.model = model
        self.summary_model = summary_model
        self.checkpointer = checkpointer
        self.fallback_middleware = fallback_middleware
        self.model_override = model_override
        self.runs = RunRepository(session, user_id)
        self.conversations = ConversationRepository(session, user_id)
        self.approvals = ApprovalRepository(session, user_id)
        self.audit = AuditRepository(session, user_id)
        self._evidence: dict[str, EvidenceLedger] = {}

    def _config(self, thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": f"{self.user_id}:{thread_id}"}}

    def _build(self, agent_name: str, thread_id: str, run_id: str) -> Any:
        profile = agent_registry.get(agent_name)
        if self.fallback_middleware is not None:
            bind_run = getattr(self.fallback_middleware, "bind_run", None)
            if bind_run is not None:
                async def publish_status(
                    event_type: str,
                    *,
                    run_id: str,
                    **data: Any,
                ) -> None:
                    await run_event_bus.publish(run_id, event_type, **data)

                bind_run(run_id, publish_status)
        context = ToolContext(
            session=self.session,
            user_id=self.user_id,
            storage=self.storage,
            run_id=run_id,
            thread_id=thread_id,
            # Production runs use the routed designer model for roadmap tools;
            # explicitly injected models remain available to tests/embedders.
            model=self.model if self.model_override else None,
            evidence=self._evidence.setdefault(run_id, EvidenceLedger()),
        )
        return build_agent(
            profile,
            model=self.model,
            tools=build_tools(agent_name, context),
            checkpointer=self.checkpointer,
            middleware=(
                [self.fallback_middleware] if self.fallback_middleware else ()
            ),
            summary_model=self.summary_model,
        )

    async def _read_approvals(self, run_id: str) -> list[ApprovalRead]:
        return [
            ApprovalRead.model_validate(item)
            for item in await self.approvals.list_for_run(run_id)
        ]

    @staticmethod
    def _provider_error(error: BaseException) -> str:
        """Return a bounded provider diagnostic without exposing secrets."""

        status = getattr(error, "status_code", None)
        response = getattr(error, "response", None)
        body = getattr(response, "text", None)
        parts = [str(error).strip() or type(error).__name__]
        if status is not None:
            parts.insert(0, f"provider_status={status}")
        if body:
            text = str(body).replace("\r", " ").replace("\n", " ").strip()
            parts.append(f"provider_body={text[:1000]}")
        return " | ".join(parts)

    async def run(self, request: AgentRequest) -> RunOutcome:
        """Start a new run, persist messages, and return its terminal state."""
        prepared = await self.prepare(request)
        return await self.execute_prepared(request, prepared)

    async def prepare(self, request: AgentRequest) -> PreparedAgentRun:
        """Persist a user message and pending run before queueing it."""
        agent_registry.get(request.agent_name)
        conversation = await self.conversations.ensure(request.thread_id)
        prior_messages = await self.conversations.list_recent_messages(
            conversation, limit=200
        )
        message_metadata = {}
        if request.context_resource_ids:
            message_metadata["context_resource_ids"] = list(request.context_resource_ids)
        await self.conversations.add_message(
            conversation,
            request.message,
            role=MessageRole.USER,
            metadata=message_metadata,
        )
        run = await self.runs.create(
            agent_name=request.agent_name,
            conversation_id=conversation.id,
            input_data={
                "thread_id": request.thread_id,
                "message": request.message,
                "context_resource_ids": list(request.context_resource_ids),
            },
        )
        await self.session.commit()

        return PreparedAgentRun(
            run_id=run.id,
            conversation_id=conversation.id,
            prior_messages=tuple(
                (
                    "assistant" if message.role == MessageRole.ASSISTANT else "user",
                    message.content,
                )
                for message in prior_messages
            ),
        )

    async def execute_prepared(
        self, request: AgentRequest, prepared: PreparedAgentRun
    ) -> RunOutcome:
        """Execute an already persisted run and save its terminal outcome."""
        run = await self.runs.get(prepared.run_id)
        if run is None:
            raise NotFoundError("Run not found")
        # Keep the id in a plain local: ORM instances are expired by every
        # commit, and reading run.id from a failed session raises
        # PendingRollbackError, hiding the real error.
        run_id = run.id

        # A queued run becomes running only after a worker has claimed it.
        await self.runs.mark_running(run)
        await self.session.commit()

        span = run_tracer.start(
            "agent.run", run_id, agent=request.agent_name, thread=request.thread_id
        )
        metrics.increment("agent.run.started")
        audit_trail.record(
            user_id=self.user_id,
            action="agent.run.started",
            resource_type="run",
            resource_id=run_id,
            details={"agent": request.agent_name},
        )
        await self.audit.flush(audit_trail.entries)
        run_event_bus.register_task(run_id, asyncio.current_task())
        try:
            await run_event_bus.publish(
                run_id, "started", agent=request.agent_name, thread=request.thread_id
            )
            agent = self._build(request.agent_name, request.thread_id, run_id)
            config = self._config(request.thread_id)
            checkpoint = await agent.aget_state(config)
            if checkpoint.values.get("messages"):
                messages = [{"role": "user", "content": request.message}]
            else:
                messages = [
                    {"role": role, "content": content}
                    for role, content in prepared.prior_messages
                ]
                messages.append({"role": "user", "content": request.message})
            await run_event_bus.publish(run_id, "working")
            result = await agent.ainvoke(
                {"messages": messages},
                config,
            )
            try:
                return await self._finish(
                    run, prepared.conversation_id, result, span
                )
            except VerificationError:
                # The answer claimed a side effect no tool performed. Give the
                # model one chance to actually execute it (or retract it)
                # instead of failing the whole run.
                await run_event_bus.publish(
                    run_id,
                    "working",
                    message="Vérification: action non prouvée, nouvelle tentative.",
                )
                result = await agent.ainvoke(
                    {"messages": [{"role": "user", "content": _VERIFICATION_CORRECTION}]},
                    config,
                )
                return await self._finish(
                    run, prepared.conversation_id, result, span
                )
        except asyncio.CancelledError:
            await self._persist_cancelled(run_id)
            metrics.increment("agent.run.cancelled")
            await run_event_bus.publish(run_id, "cancelled")
            run_tracer.finish(span)
            raise
        except Exception as exc:
            error = self._provider_error(exc)
            await self._persist_failure(run_id, error)
            metrics.increment("agent.run.failed")
            self._evidence.pop(run_id, None)
            await run_event_bus.publish(run_id, "failed", error=error)
            audit_trail.record(
                user_id=self.user_id,
                action="agent.run.failed",
                resource_type="run",
                resource_id=run_id,
                details={"error": error},
            )
            await self.audit.flush(audit_trail.entries)
            await self.session.commit()
            run_tracer.finish(span)
            raise
        finally:
            run_event_bus.unregister_task(run_id)

    async def _persist_failure(self, run_id: str, error: str) -> None:
        """Save a failed status even when the session is mid-transaction."""

        await self.session.rollback()
        run = await self.runs.get(run_id)
        if run is None:
            return
        await self.runs.fail(run, error=error)
        await self.audit.flush(audit_trail.entries)
        await self.session.commit()

    async def _persist_cancelled(self, run_id: str) -> None:
        await self.session.rollback()
        run = await self.runs.get(run_id)
        if run is None:
            return
        await self.runs.cancel(run)
        await self.session.commit()

    async def resume(
        self, run_id: str, approval_id: str, decision: ApprovalDecision
    ) -> RunOutcome:
        """Resume an interrupted run after a human decision."""

        run = await self.runs.get(run_id)
        if run is None:
            raise NotFoundError("Run not found")
        approval = await self.approvals.get(approval_id)
        if approval is None or approval.run_id != run.id:
            raise NotFoundError("Approval not found")
        if run.status != RunStatus.INTERRUPTED:
            raise NotFoundError("Run is not waiting for approval")

        pending = dict(run.output_data or {})
        pending.setdefault("interrupts", [])
        await self.approvals.decide(
            approval, approved=decision.approved, reason=decision.reason
        )
        # Claim the run in the same transaction as the decision: a duplicated
        # decision (double tap, retried request) must not resume the run twice,
        # and a half-applied decision must never leave it stuck.
        await self.runs.mark_running(run)
        await self.session.commit()

        span = run_tracer.start(
            "agent.run.resume", run_id, approval_id=approval.id
        )
        metrics.increment("agent.run.resumed")
        audit_trail.record(
            user_id=self.user_id,
            action="agent.run.decided",
            resource_type="approval",
            resource_id=approval.id,
            details={"approved": decision.approved},
        )
        await self.audit.flush(audit_trail.entries)
        await self.session.commit()
        await run_event_bus.publish(run_id, "resumed", approval_id=approval.id)
        command: Command = build_resume_command(
            pending, await self.approvals.list_for_run(run_id)
        )
        input_data = dict(run.input_data or {})
        agent_name = run.agent_name
        thread_id = str(input_data.get("thread_id", ""))
        try:
            agent = self._build(agent_name, thread_id, run_id)
            result = await agent.ainvoke(command, self._config(thread_id))
            return await self._finish(run, run.conversation_id, result, span)
        except Exception as exc:
            error = self._provider_error(exc)
            await self._persist_failure(run_id, error)
            metrics.increment("agent.run.failed")
            self._evidence.pop(run_id, None)
            await run_event_bus.publish(run_id, "failed", error=error)
            run_tracer.finish(span)
            raise

    async def _finish(
        self,
        run: Any,
        conversation_id: str | None,
        result: Any,
        span: Any,
    ) -> RunOutcome:
        interrupts = extract_interrupts(result)
        if interrupts:
            for interrupt in interrupts:
                payload = approval_payload(interrupt)
                await self.approvals.create(
                    run.id, payload.get("tool_name", "unknown"), payload
                )
            await self.runs.interrupt(
                run,
                pending={
                    "interrupts": [approval_payload(item) for item in interrupts],
                    "thread_id": (run.input_data or {}).get("thread_id"),
                    "agent_name": run.agent_name,
                },
            )
            await self.session.commit()
            metrics.increment("agent.run.interrupted")
            await run_event_bus.publish(
                run.id,
                "interrupted",
                approvals=[
                    item.model_dump(mode="json")
                    for item in await self._read_approvals(run.id)
                ],
            )
            run_tracer.finish(span)
            return RunOutcome(
                run_id=run.id,
                thread_id=str((run.input_data or {}).get("thread_id", "")),
                status=RunStatus.INTERRUPTED,
                approvals=await self._read_approvals(run.id),
            )

        answer = extract_answer(result)
        # Do not drop the ledger before verification: a corrective retry reuses
        # the same tool context and must still see the recorded mutations.
        evidence = self._evidence.get(run.id, EvidenceLedger())
        verify_answer(answer, evidence)
        self._evidence.pop(run.id, None)
        if answer and conversation_id:
            conversation = await self.conversations.get(conversation_id)
            if conversation is not None:
                await self.conversations.add_message(
                    conversation, answer, role=MessageRole.ASSISTANT
                )
        await self.runs.finish(
            run,
            output={"answer": answer, "mutations": evidence.as_dicts()},
        )
        await self.session.commit()
        metrics.increment("agent.run.succeeded")
        audit_trail.record(
            user_id=self.user_id,
            action="agent.run.succeeded",
            resource_type="run",
            resource_id=run.id,
        )
        await self.audit.flush(audit_trail.entries)
        await self.session.commit()
        await run_event_bus.publish(run.id, "succeeded", answer=answer)
        run_tracer.finish(span)
        return RunOutcome(
            run_id=run.id,
            thread_id=str((run.input_data or {}).get("thread_id", "")),
            status=RunStatus.SUCCEEDED,
            answer=answer,
            approvals=await self._read_approvals(run.id),
        )


__all__ = ["AgentRequest", "AgentRuntime"]
