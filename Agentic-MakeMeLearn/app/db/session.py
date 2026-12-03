"""PostgreSQL async engine and session management."""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings


class _DatabaseState:  # pylint: disable=too-few-public-methods
    """Process-wide engine and session factory."""

    def __init__(self) -> None:
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker[AsyncSession] | None = None


_STATE = _DatabaseState()


def init_db(
    url: str | None = None,
    *,
    echo: bool | None = None,
    autoflush: bool = False,
) -> AsyncEngine:
    """Initialise the process-wide engine and session factory."""

    if _STATE.engine is not None:
        return _STATE.engine

    if url is None:
        settings = get_settings()
        url = settings.database_url
        resolved_echo = settings.debug if echo is None else echo
    else:
        resolved_echo = False if echo is None else echo

    if not url.startswith(("postgresql+asyncpg://", "postgresql+psycopg://")):
        raise ValueError("The application database must use PostgreSQL")

    _STATE.engine = create_async_engine(
        url, echo=resolved_echo, pool_pre_ping=True
    )
    _STATE.session_factory = async_sessionmaker(
        _STATE.engine,
        expire_on_commit=False,
        autoflush=autoflush,
    )
    return _STATE.engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the configured session factory."""

    if _STATE.session_factory is None:
        raise RuntimeError("Database is not initialised; call init_db() first")
    return _STATE.session_factory


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped session for dependency injection."""

    async with get_session_factory()() as session:
        yield session


def reset_db() -> None:
    """Reset module state. Intended for isolated test setup."""

    _STATE.engine = None
    _STATE.session_factory = None


async def dispose_engine() -> None:
    """Dispose the current engine and clear the module state."""

    if _STATE.engine is not None:
        await _STATE.engine.dispose()
    _STATE.engine = None
    _STATE.session_factory = None
