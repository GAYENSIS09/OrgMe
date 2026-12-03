"""Logging setup for the backend."""

from __future__ import annotations

import logging


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging once, in an idempotent way."""

    root = logging.getLogger()
    normalized = level.upper()
    if root.handlers:
        root.setLevel(normalized)
    else:
        logging.basicConfig(
            level=normalized,
            format="%(asctime)s %(levelname)s %(name)s | %(message)s",
        )

    # SQLAlchemy engine echo logs statements through both its logger and a
    # duplicate handler; keep it at WARNING unless explicitly debugging SQL.
    sqlalchemy_engine = logging.getLogger("sqlalchemy.engine")
    sqlalchemy_engine.setLevel(logging.WARNING)
    sqlalchemy_engine.propagate = False
