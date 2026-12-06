"""Agent runtime endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.agents.schemas.config import AgentProfile, RunOutcome
from app.api.v1.dependencies import get_agent_service
from app.schemas.approval import ApprovalDecision, ApprovalRead
from app.schemas.conversation import ChatRequest
from app.schemas.run import RunDetail, RunRead
from app.services.agent_service import AgentService

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentProfile])
async def list_agents(
    service: AgentService = Depends(get_agent_service),
) -> list[AgentProfile]:
    return await service.list_agents()


@router.post("/chat", response_model=RunOutcome)
async def chat(
    payload: ChatRequest, service: AgentService = Depends(get_agent_service)
) -> RunOutcome:
    return await service.chat(payload)


@router.post("/chat/async", response_model=RunOutcome, status_code=202)
async def start_chat(
    payload: ChatRequest,
    service: AgentService = Depends(get_agent_service),
) -> RunOutcome:
    """Start an agent run and return its id before model execution completes."""
    return await service.start_chat(payload)


@router.get("/runs", response_model=list[RunRead])
async def list_runs(
    service: AgentService = Depends(get_agent_service),
) -> list[RunRead]:
    return await service.list_runs()


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(
    run_id: str,
    service: AgentService = Depends(get_agent_service),
) -> RunDetail:
    return await service.get_run(run_id)


@router.post("/runs/{run_id}/cancel", response_model=RunRead)
async def cancel_run(
    run_id: str,
    service: AgentService = Depends(get_agent_service),
) -> RunRead:
    return await service.cancel(run_id)


@router.get("/runs/{run_id}/events")
async def stream_run(
    run_id: str,
    service: AgentService = Depends(get_agent_service),
) -> StreamingResponse:
    # Ownership is checked before a long-lived connection is opened.
    await service.ensure_run(run_id)
    return StreamingResponse(
        service.stream_events(run_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/approvals", response_model=list[ApprovalRead])
async def list_approvals(
    run_id: str | None = None,
    service: AgentService = Depends(get_agent_service),
) -> list[ApprovalRead]:
    return await service.list_approvals(run_id=run_id)


@router.post(
    "/approvals/{approval_id}/decide",
    response_model=RunOutcome,
    status_code=202,
)
async def decide(
    approval_id: str,
    payload: ApprovalDecision,
    service: AgentService = Depends(get_agent_service),
) -> RunOutcome:
    """Accept a decision and let the worker resume the run.

    The response is the run's current state. Repeating the call is safe: an
    already decided approval returns the same state instead of an error.
    """

    return await service.decide(approval_id, payload)
