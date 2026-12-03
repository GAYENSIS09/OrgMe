"""Optional real external calendar connections (OAuth + sync)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from app.api.v1.dependencies import get_calendar_connection_service
from app.db.enums import CalendarProvider
from app.schemas.calendar_connection import (
    CalendarConnectRequest,
    CalendarConnectResponse,
    CalendarConnectionRead,
    CalendarCredentialsUpsert,
    CalendarOAuthCallback,
    CalendarSyncResult,
)
from app.services.calendar_connection_service import CalendarConnectionService

router = APIRouter(prefix="/calendar/connections", tags=["calendar"])


@router.get("", response_model=list[CalendarConnectionRead])
async def list_connections(
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> list[CalendarConnectionRead]:
    return await service.list_connections()


@router.put("/credentials", response_model=CalendarConnectionRead)
async def upsert_calendar_credentials(
    payload: CalendarCredentialsUpsert,
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> CalendarConnectionRead:
    return await service.upsert_credentials(payload)


@router.post("/connect", response_model=CalendarConnectResponse)
async def connect_calendar(
    payload: CalendarConnectRequest,
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> CalendarConnectResponse:
    return await service.connect(payload.provider, redirect_uri=payload.redirect_uri)


@router.post("/callback", response_model=CalendarConnectionRead)
async def calendar_oauth_callback(
    payload: CalendarOAuthCallback,
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> CalendarConnectionRead:
    return await service.complete_oauth(
        code=payload.code, state=payload.state, redirect_uri=payload.redirect_uri
    )


@router.post("/{provider}/sync", response_model=CalendarSyncResult)
async def sync_calendar(
    provider: CalendarProvider,
    start: datetime = Query(...),
    end: datetime = Query(...),
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> CalendarSyncResult:
    return await service.sync(provider, start=start, end=end)


@router.delete("/{provider}", response_model=CalendarConnectionRead)
async def disconnect_calendar(
    provider: CalendarProvider,
    service: CalendarConnectionService = Depends(get_calendar_connection_service),
) -> CalendarConnectionRead:
    return await service.disconnect(provider)