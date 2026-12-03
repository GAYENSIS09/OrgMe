"""Application startup and shutdown hooks."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agents.runtime.checkpointer import Checkpointer
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.db.session import dispose_engine, init_db


@asynccontextmanager
async def lifespan(
    app: FastAPI, settings: Settings | None = None
) -> AsyncIterator[None]:
    resolved = settings or get_settings()
    configure_logging("DEBUG" if resolved.debug else "INFO")
    resolved.storage_local_root.mkdir(parents=True, exist_ok=True)
    init_db()

    # One pool and one saver for the whole process. ``setup()`` runs here once,
    # instead of on every chat/approval request.
    checkpointer = Checkpointer(resolved)
    app.state.checkpointer = checkpointer
    try:
        await checkpointer.start()
        yield
    finally:
        app.state.checkpointer = None
        await checkpointer.stop()
        await dispose_engine()
