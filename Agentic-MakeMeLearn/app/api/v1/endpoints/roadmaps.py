"""Roadmap generation, scheduling and progress endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.dependencies import (
    get_learning_designer,
    get_progress_service,
    get_scheduling_service,
)
from app.schemas.calendar import ScheduleBody, ScheduleRequest, ScheduleResult
from app.schemas.learning import (
    ActivityCompletion,
    RoadmapGenerateRequest,
    RoadmapRead,
    RoadmapSummary,
)
from app.services.learning_designer_service import LearningDesignerService
from app.services.notification_service import ProgressService
from app.services.scheduling_service import SchedulingService

router = APIRouter(prefix="/roadmaps", tags=["roadmaps"])


@router.post("/generate", response_model=RoadmapRead, status_code=status.HTTP_201_CREATED)
async def generate_roadmap(
    payload: RoadmapGenerateRequest,
    service: LearningDesignerService = Depends(get_learning_designer),
) -> RoadmapRead:
    roadmap = await service.generate(
        payload.goal_id,
        source_resource_id=payload.source_resource_id,
        extra_context=payload.extra_context,
    )
    return await service.read(roadmap.id)


@router.get("", response_model=list[RoadmapSummary])
async def list_roadmaps(
    goal_id: str | None = None,
    service: LearningDesignerService = Depends(get_learning_designer),
) -> list[RoadmapSummary]:
    return await service.list(goal_id=goal_id)


@router.get("/{roadmap_id}", response_model=RoadmapRead)
async def get_roadmap(
    roadmap_id: str,
    service: LearningDesignerService = Depends(get_learning_designer),
) -> RoadmapRead:
    return await service.read(roadmap_id)


@router.delete("/{roadmap_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_roadmap(
    roadmap_id: str,
    service: LearningDesignerService = Depends(get_learning_designer),
) -> None:
    """Delete a roadmap and the calendar sessions of its activities."""
    await service.delete(roadmap_id)


@router.post("/{roadmap_id}/schedule", response_model=ScheduleResult)
async def schedule_roadmap(
    roadmap_id: str,
    payload: ScheduleBody,
    service: SchedulingService = Depends(get_scheduling_service),
) -> ScheduleResult:
    return await service.schedule(
        ScheduleRequest(roadmap_id=roadmap_id, **payload.model_dump())
    )


@router.post("/activities/{activity_id}/complete")
async def complete_activity(
    activity_id: str,
    payload: ActivityCompletion,
    service: ProgressService = Depends(get_progress_service),
) -> dict:
    return await service.confirm(activity_id, note=payload.note)
