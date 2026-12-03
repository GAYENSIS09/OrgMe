"""Learning activity notes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.dependencies import get_activity_note_service
from app.schemas.activity_note import ActivityNoteCreate, ActivityNoteRead
from app.services.activity_note_service import ActivityNoteService

router = APIRouter(prefix="/learning", tags=["learning"])


@router.post(
    "/activities/{activity_id}/notes",
    response_model=ActivityNoteRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_note(
    activity_id: str,
    payload: ActivityNoteCreate,
    service: ActivityNoteService = Depends(get_activity_note_service),
) -> ActivityNoteRead:
    return await service.add_note(activity_id, payload)


@router.get(
    "/activities/{activity_id}/notes", response_model=list[ActivityNoteRead]
)
async def list_notes(
    activity_id: str,
    service: ActivityNoteService = Depends(get_activity_note_service),
) -> list[ActivityNoteRead]:
    return await service.list_notes(activity_id)
