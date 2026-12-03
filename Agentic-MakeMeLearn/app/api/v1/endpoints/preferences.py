"""User preference endpoints, including weekly availability and study goals."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.dependencies import get_preference_service
from app.schemas.preference import PreferenceInput, PreferenceUpdate
from app.services.preference_service import PreferenceService

router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.get("", response_model=PreferenceInput)
async def get_preferences(
    service: PreferenceService = Depends(get_preference_service),
) -> PreferenceInput:
    return PreferenceInput.model_validate(await service.get_or_create())


@router.put("", response_model=PreferenceInput)
async def update_preferences(
    payload: PreferenceUpdate,
    service: PreferenceService = Depends(get_preference_service),
) -> PreferenceInput:
    return PreferenceInput.model_validate(await service.update(payload))
