"""Document analysis endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.dependencies import get_document_service
from app.schemas.document import DocumentAnalysis
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/{resource_id}/analyze", response_model=DocumentAnalysis)
async def analyze_document(
    resource_id: str,
    service: DocumentService = Depends(get_document_service),
) -> DocumentAnalysis:
    return await service.analyze(resource_id)
