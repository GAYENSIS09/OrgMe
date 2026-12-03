"""Aggregated version-1 API router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    auth,
    calendar,
    calendar_connections,
    conversations,
    documents,
    files,
    evaluation,
    goals,
    learning,
    memory,
    notifications,
    observability,
    preferences,
    roadmaps,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(agents.router)
api_router.include_router(users.router)
api_router.include_router(goals.router)
api_router.include_router(files.router)
api_router.include_router(documents.router)
api_router.include_router(roadmaps.router)
api_router.include_router(learning.router)
api_router.include_router(preferences.router)
api_router.include_router(calendar.router)
api_router.include_router(calendar_connections.router)
api_router.include_router(conversations.router)
api_router.include_router(notifications.router)
api_router.include_router(memory.router)
api_router.include_router(evaluation.router)
api_router.include_router(observability.router)
