"""Evaluation endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.dependencies import UserContext, get_user_context
from app.schemas.evaluation import EvaluationReport
from app.services.evaluation_service import EvaluationService

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/report", response_model=EvaluationReport)
async def read_report(
    context: UserContext = Depends(get_user_context),
) -> EvaluationReport:
    return await EvaluationService(context.session, context.user_id).report()
