"""Calendar endpoints."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import PlainTextResponse

from app.api.v1.dependencies import get_calendar_service
from app.schemas.calendar import CalendarEventCreate, CalendarEventRead, ScheduleRevisionRead
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.post("/events", response_model=CalendarEventRead)
async def create_event(
    payload: CalendarEventCreate,
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarEventRead:
    return await service.create(payload)


@router.get("/events/export.ics", response_class=PlainTextResponse)
async def export_calendar_ics(
    start: datetime,
    end: datetime,
    service: CalendarService = Depends(get_calendar_service),
) -> str:
    return await service.export_ics(start, end)


@router.post("/events/import.ics")
async def import_calendar_ics(
    file: UploadFile = File(...),
    service: CalendarService = Depends(get_calendar_service),
) -> dict[str, int]:
    content = (await file.read()).decode("utf-8", errors="replace")
    return await service.import_ics(content)


@router.get("/events", response_model=list[CalendarEventRead])
async def list_events(
    start: datetime,
    end: datetime,
    service: CalendarService = Depends(get_calendar_service),
) -> list[CalendarEventRead]:
    return await service.list_between(start, end)


@router.get("/revisions", response_model=list[ScheduleRevisionRead])
async def list_revisions(
    service: CalendarService = Depends(get_calendar_service),
) -> list[ScheduleRevisionRead]:
    return await service.list_revisions()
