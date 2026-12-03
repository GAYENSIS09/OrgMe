"""Storage backend selection.

Only the isolated filesystem backend is implemented in this phase; S3 support
belongs to a later deployment phase.
"""

from __future__ import annotations

from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings


def build_storage_backend(settings: Settings) -> FilesystemBackend:
    if settings.storage_backend != "filesystem":
        raise ValueError(
            f"Storage backend '{settings.storage_backend}' is not implemented yet"
        )
    return FilesystemBackend(settings.storage_local_root)
