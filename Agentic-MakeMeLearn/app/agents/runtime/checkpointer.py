"""PostgreSQL checkpointer lifecycle for agent runs.

The FastAPI application opens one connection pool and one
:class:`AsyncPostgresSaver` during its lifespan. Requests reuse that saver and
stay isolated through their ``thread_id``; they no longer open a connection or
run schema migrations on the hot path.

Celery tasks and tests keep using :func:`checkpointer_session`: they run one
short-lived event loop per unit of work, so they cannot share the
lifespan-owned pool.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any, Self

from app.core.config import Settings, get_settings

if TYPE_CHECKING:
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
    from psycopg_pool import AsyncConnectionPool

# Arbitrary 64-bit key serialising concurrent setup() runs. Multi-process
# deployments start every worker at the same time and must not race on the
# checkpoint migration table.
_SETUP_ADVISORY_LOCK_KEY = 0x4C47_434B  # "LGCK"


def _psycopg_url(url: str) -> str:
    """Normalise SQLAlchemy-style PostgreSQL URLs for psycopg."""

    for prefix in (
        "postgresql+asyncpg://",
        "postgresql+psycopg://",
        "postgresql://",
        "postgres://",
    ):
        if url.startswith(prefix):
            return "postgresql://" + url[len(prefix) :]
    raise ValueError("The LangGraph checkpointer must use PostgreSQL")


class Checkpointer:
    """Process-wide LangGraph saver backed by a psycopg connection pool.

    ``AsyncPostgresSaver`` is not concurrency-safe when it wraps a single
    connection. Wrapping an ``AsyncConnectionPool`` makes parallel runs safe:
    each cursor operation borrows its own pooled connection, while conversations
    remain isolated by their ``thread_id``.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        min_size: int = 1,
        max_size: int = 10,
    ) -> None:
        resolved = settings or get_settings()
        url = resolved.checkpoint_database_url or resolved.database_url
        self._conninfo = _psycopg_url(url)
        self._min_size = min_size
        self._max_size = max_size
        self._pool: AsyncConnectionPool | None = None
        self._saver: AsyncPostgresSaver | None = None

    @property
    def saver(self) -> AsyncPostgresSaver:
        """Return the started saver, or fail loudly when used too early."""

        if self._saver is None:
            raise RuntimeError("Checkpointer is not started")
        return self._saver

    async def start(self) -> Self:
        """Open the pool and apply checkpoint migrations exactly once."""

        if self._saver is not None:
            return self

        # pylint: disable=import-outside-toplevel
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import AsyncConnectionPool

        pool = AsyncConnectionPool(
            conninfo=self._conninfo,
            min_size=self._min_size,
            max_size=self._max_size,
            open=False,
            kwargs={
                "autocommit": True,
                "prepare_threshold": 0,
                "row_factory": dict_row,
            },
        )
        await pool.open(wait=True)
        try:
            saver = AsyncPostgresSaver(pool)
            await self._setup_with_lock(saver)
        except BaseException:
            await pool.close()
            raise

        self._pool = pool
        self._saver = saver
        return self

    async def stop(self) -> None:
        """Close the pool and forget the saver."""

        self._saver = None
        pool, self._pool = self._pool, None
        if pool is not None:
            await pool.close()

    async def __aenter__(self) -> Self:
        return await self.start()

    async def __aexit__(self, *_exc: object) -> None:
        await self.stop()

    async def _setup_with_lock(self, saver: AsyncPostgresSaver) -> None:
        """Run ``saver.setup()`` under a PostgreSQL advisory lock.

        Without the lock, several application or Celery processes starting
        together can race while creating and migrating the checkpoint tables.
        The lock lives on a dedicated connection and is released in ``finally``.
        """

        # pylint: disable=import-outside-toplevel
        from psycopg import AsyncConnection
        from psycopg.rows import dict_row

        async with await AsyncConnection.connect(
            self._conninfo,
            autocommit=True,
            prepare_threshold=0,
            row_factory=dict_row,
        ) as lock_connection:
            await lock_connection.execute(
                "SELECT pg_advisory_lock(%s)", (_SETUP_ADVISORY_LOCK_KEY,)
            )
            try:
                await saver.setup()
            finally:
                await lock_connection.execute(
                    "SELECT pg_advisory_unlock(%s)", (_SETUP_ADVISORY_LOCK_KEY,)
                )


@asynccontextmanager
async def checkpointer_session(
    settings: Settings | None = None,
) -> AsyncIterator[Any]:
    """Yield an isolated saver for Celery tasks and tests.

    These callers cannot reuse the API's lifespan-owned pool: the pool is
    opened and closed inside the task's event loop. The FastAPI request path
    uses the lifespan-owned :class:`Checkpointer` instead.
    """

    async with Checkpointer(settings) as checkpointer:
        yield checkpointer.saver


__all__ = ["Checkpointer", "checkpointer_session"]
