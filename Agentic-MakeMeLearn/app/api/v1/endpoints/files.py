"""Multi-format upload and resource access endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse

from app.api.v1.dependencies import get_file_service, get_resource_service
from app.core.exceptions import NotFoundError
from app.schemas.file import ResourceRead, UploadResult
from app.services.file_service import FileService
from app.services.resource_service import ResourceService

router = APIRouter(prefix="/files", tags=["files"])


@router.post("/upload", response_model=UploadResult)
async def upload_file(
    file: UploadFile = File(...),
    service: FileService = Depends(get_file_service),
) -> UploadResult:
    data = await file.read()
    return await service.upload(
        file.filename or "upload.bin",
        data,
        media_type=file.content_type,
    )


@router.get("", response_model=list[ResourceRead])
async def list_resources(
    service: ResourceService = Depends(get_resource_service),
) -> list[ResourceRead]:
    return [service.to_read(resource) for resource in await service.list()]


@router.get("/{resource_id}", response_model=ResourceRead)
async def get_resource(
    resource_id: str,
    service: ResourceService = Depends(get_resource_service),
) -> ResourceRead:
    resource = await service.get(resource_id)
    if resource is None:
        raise NotFoundError("Resource not found")
    return service.to_read(resource)


@router.get("/{resource_id}/open")
async def open_resource(
    resource_id: str,
    service: FileService = Depends(get_file_service),
) -> FileResponse:
    path, media_type = await service.open_resource_with_media_type(resource_id)
    return FileResponse(path, media_type=media_type)
