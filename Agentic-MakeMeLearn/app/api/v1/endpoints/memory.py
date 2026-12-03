"""Long-term memory endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import UserContext, get_user_context
from app.schemas.memory import MemoryCreate, MemoryRead
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


def _service(context: UserContext) -> MemoryService:
    return MemoryService(context.session, context.user_id)


@router.post("", response_model=MemoryRead, status_code=status.HTTP_201_CREATED)
async def add_memory(
    payload: MemoryCreate,
    context: UserContext = Depends(get_user_context),
) -> MemoryRead:
    return await _service(context).add(payload)


@router.get("", response_model=list[MemoryRead])
async def list_memory(
    limit: int = Query(default=50, ge=1, le=200),
    context: UserContext = Depends(get_user_context),
) -> list[MemoryRead]:
    return await _service(context).list(limit=limit)


@router.get("/search", response_model=list[MemoryRead])
async def search_memory(
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    context: UserContext = Depends(get_user_context),
) -> list[MemoryRead]:
    return await _service(context).search(q, limit=limit)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: str,
    context: UserContext = Depends(get_user_context),
) -> None:
    await _service(context).delete(memory_id)
