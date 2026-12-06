"""Application entry point: routing, lifespan and error translation."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.lifespan import lifespan
from app.models.routing import ModelRouter, RoutingRequest, TaskKind

app = FastAPI(
    title="Agentic-MakeMeLearn",
    version="0.1.0",
    description="FastAPI + DeepAgents Platform",
    lifespan=lifespan,
)

app.include_router(
    api_router,
    prefix="/api/v1",
)


@app.exception_handler(AppError)
async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    """Translate a domain error into the public API error envelope."""

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe used by deployment tooling."""

    return {"status": "healthy"}


@app.get("/v1/models")
async def list_model_ids() -> dict[str, Any]:
    """OpenAI-compatible model listing for clients that probe this path.

    The real API lives under ``/api/v1``; this only answers the discovery call
    some OpenAI-style clients make before talking to a server.
    """

    router = ModelRouter(get_settings())
    data = [
        {
            "id": route.openai_model,
            "object": "model",
            "owned_by": route.provider.id,
        }
        for route in router.candidates(RoutingRequest(task=TaskKind.CHAT))
    ]
    return {"object": "list", "data": data}
