"""Uvicorn event-loop factory compatible with asynchronous psycopg.

Psycopg's async implementation requires a selector loop. Uvicorn's built-in
``asyncio`` factory selects ``ProactorEventLoop`` on Windows, which makes
``AsyncConnection.connect()`` fail (the checkpointer uses exactly that call).
Point Uvicorn at this factory instead of relying on an event-loop policy, which
a subprocess does not inherit.

Uvicorn imports a custom ``--loop`` target and calls it with no arguments to
obtain an event loop instance.
"""

from __future__ import annotations

import asyncio


def selector_loop_factory() -> asyncio.AbstractEventLoop:
    """Return a loop compatible with async psycopg on every platform."""

    return asyncio.SelectorEventLoop()


__all__ = ["selector_loop_factory"]
