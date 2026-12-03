"""Development filesystem storage with strict per-user isolation."""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath

from app.core.exceptions import ValidationError

_USER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class FilesystemBackend:
    """Store files under ``root/<user_id>/...`` and refuse path escapes."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def user_dir(self, user_id: str) -> Path:
        if not _USER_ID_RE.fullmatch(user_id):
            raise ValidationError("Invalid user identifier for storage")
        directory = self.root / user_id
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    @staticmethod
    def _safe_relative(relative_path: str | Path) -> PurePosixPath:
        candidate = PurePosixPath(str(relative_path).replace("\\", "/"))
        if candidate.is_absolute() or ".." in candidate.parts or not candidate.parts:
            raise ValidationError("Invalid relative storage path")
        return candidate

    def save(self, user_id: str, relative_path: str | Path, data: bytes) -> Path:
        relative = self._safe_relative(relative_path)
        destination = self.user_dir(user_id).joinpath(*relative.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)

        temporary = destination.with_name(destination.name + ".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, destination)
        return destination

    def resolve(self, user_id: str, relative_path: str | Path) -> Path:
        relative = self._safe_relative(relative_path)
        user_root = self.user_dir(user_id).resolve()
        destination = user_root.joinpath(*relative.parts).resolve()
        if not destination.is_relative_to(user_root):
            raise ValidationError("Storage path escapes the user directory")
        return destination

    def exists(self, user_id: str, relative_path: str | Path) -> bool:
        return self.resolve(user_id, relative_path).is_file()

    def delete(self, user_id: str, relative_path: str | Path) -> None:
        path = self.resolve(user_id, relative_path)
        if path.is_file():
            path.unlink()
