from __future__ import annotations

import pytest

from app.backends.filesystem_backend import FilesystemBackend
from app.core.exceptions import ValidationError


def test_files_are_isolated_per_user(tmp_path):
    backend = FilesystemBackend(tmp_path / "store")
    path = backend.save("user-a", "resources/ab/doc.pdf", b"%PDF-1.4 test")

    assert path.read_bytes() == b"%PDF-1.4 test"
    assert backend.exists("user-a", "resources/ab/doc.pdf")
    assert not backend.exists("user-b", "resources/ab/doc.pdf")


def test_path_traversal_is_rejected(tmp_path):
    backend = FilesystemBackend(tmp_path / "store")

    with pytest.raises(ValidationError):
        backend.resolve("user-a", "../secret.txt")
    with pytest.raises(ValidationError):
        backend.save("../escape", "secret.txt", b"nope")
    with pytest.raises(ValidationError):
        backend.save("user/a", "secret.txt", b"nope")
