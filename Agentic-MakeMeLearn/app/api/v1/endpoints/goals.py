"""Goal endpoints for every assistance domain."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.dependencies import get_goal_service
from app.schemas.goal import GoalCreate, GoalRead, GoalUpdate
from app.services.goal_service import GoalService

router = APIRouter(prefix="/goals", tags=["goals"])


@router.post("", response_model=GoalRead, status_code=status.HTTP_201_CREATED)
async def create_goal(
    payload: GoalCreate, service: GoalService = Depends(get_goal_service)
) -> GoalRead:
    return await service.create(payload)


@router.get("", response_model=list[GoalRead])
async def list_goals(service: GoalService = Depends(get_goal_service)) -> list[GoalRead]:
    return await service.list()


@router.get("/{goal_id}", response_model=GoalRead)
async def get_goal(
    goal_id: str, service: GoalService = Depends(get_goal_service)
) -> GoalRead:
    return await service.get(goal_id)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_goal(
    goal_id: str, service: GoalService = Depends(get_goal_service)
) -> None:
    """Delete a goal, its roadmaps and their scheduled sessions."""
    await service.delete(goal_id)


@router.patch("/{goal_id}", response_model=GoalRead)
async def update_goal(
    goal_id: str,
    payload: GoalUpdate,
    service: GoalService = Depends(get_goal_service),
) -> GoalRead:
    return await service.update(goal_id, payload)
