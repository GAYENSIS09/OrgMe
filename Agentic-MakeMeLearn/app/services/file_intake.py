"""Format detection for every file family accepted by the platform.

Uploads are accepted by extension *and* by content signature: a ``.png`` that
contains plain text is rejected instead of being misrouted to a vision model.
Detection is deliberately dependency-free so the upload endpoint stays cheap.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from pathlib import PurePath
from typing import Callable

from app.core.exceptions import ValidationError
from app.db.enums import ResourceKind

PDF = "pdf"
TEXT = "text"
HTML = "html"
DOCX = "docx"
SPREADSHEET = "spreadsheet"
EPUB = "epub"
IMAGE = "image"
AUDIO = "audio"
VIDEO = "video"

# Analysis modality: local extraction, or the frontier-model capability needed
# when no local text can be extracted.
LOCAL = "local"
VISION = "vision"
TRANSCRIPTION = "transcription"


@dataclass(frozen=True)
class FileFormat:
    key: str
    family: str
    media_type: str
    kind: ResourceKind
    extensions: tuple[str, ...]
    modality: str
    signature: Callable[[bytes], bool] | None = None
    zip_marker: str | None = None

    @property
    def extension(self) -> str:
        return self.extensions[0]


def _starts_with(prefix: bytes) -> Callable[[bytes], bool]:
    return lambda data: data.startswith(prefix)


def _webp(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def _wav(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"


def _avi(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"AVI "


def _mp3(data: bytes) -> bool:
    return data.startswith(b"ID3") or (
        len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0
    )


def _m4a(data: bytes) -> bool:
    return len(data) >= 12 and data[4:8] == b"ftyp"


def _aac(data: bytes) -> bool:
    return len(data) >= 2 and data[0] == 0xFF and data[1] & 0xF6 == 0xF0


def _matroska(data: bytes) -> bool:
    return data.startswith(b"\x1a\x45\xdf\xa3")


_TEXT_EXTENSIONS = (
    "txt",
    "md",
    "markdown",
    "csv",
    "tsv",
    "json",
    "jsonl",
    "yaml",
    "yml",
    "toml",
    "ini",
    "xml",
    "svg",
    "log",
    "rst",
    "tex",
    "py",
    "ts",
    "tsx",
    "js",
    "jsx",
    "java",
    "go",
    "rs",
    "c",
    "h",
    "cpp",
    "hpp",
    "cs",
    "rb",
    "php",
    "sh",
    "sql",
    "dockerfile",
    "makefile",
)

_FORMATS: tuple[FileFormat, ...] = (
    FileFormat(
        PDF,
        "application",
        "application/pdf",
        ResourceKind.PDF,
        ("pdf",),
        LOCAL,
        signature=_starts_with(b"%PDF"),
    ),
    FileFormat(
        TEXT,
        "text",
        "text/plain",
        ResourceKind.OTHER,
        _TEXT_EXTENSIONS,
        LOCAL,
    ),
    FileFormat(
        HTML,
        "text",
        "text/html",
        ResourceKind.WEB,
        ("html", "htm"),
        LOCAL,
    ),
    FileFormat(
        DOCX,
        "application",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ResourceKind.OTHER,
        ("docx",),
        LOCAL,
        zip_marker="word/document.xml",
    ),
    FileFormat(
        SPREADSHEET,
        "application",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ResourceKind.OTHER,
        ("xlsx", "xlsm"),
        LOCAL,
        zip_marker="xl/workbook.xml",
    ),
    FileFormat(
        EPUB,
        "application",
        "application/epub+zip",
        ResourceKind.EPUB,
        ("epub",),
        LOCAL,
        zip_marker="META-INF/container.xml",
    ),
    FileFormat(
        IMAGE,
        "image",
        "image/png",
        ResourceKind.IMAGE,
        ("png", "jpg", "jpeg", "webp", "gif", "bmp", "tif", "tiff"),
        VISION,
        signature=lambda data: (
            data.startswith(b"\x89PNG\r\n\x1a\n")
            or data.startswith(b"\xff\xd8\xff")
            or data.startswith((b"GIF87a", b"GIF89a"))
            or data.startswith(b"BM")
            or data.startswith((b"II*\x00", b"MM\x00*"))
            or _webp(data)
        ),
    ),
    FileFormat(
        AUDIO,
        "audio",
        "audio/mpeg",
        ResourceKind.AUDIO,
        ("mp3", "wav", "m4a", "ogg", "flac", "aac"),
        TRANSCRIPTION,
        signature=lambda data: (
            _mp3(data)
            or _wav(data)
            or _m4a(data)
            or data.startswith((b"OggS", b"fLaC"))
            or _aac(data)
        ),
    ),
    FileFormat(
        VIDEO,
        "video",
        "video/mp4",
        ResourceKind.VIDEO,
        ("mp4", "mov", "webm", "avi", "mkv"),
        TRANSCRIPTION,
        signature=lambda data: _m4a(data) or _matroska(data) or _avi(data),
    ),
)

_MEDIA_TYPES = {
    "md": "text/markdown",
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "json": "application/json",
    "jsonl": "application/x-ndjson",
    "yaml": "application/x-yaml",
    "yml": "application/x-yaml",
    "xml": "application/xml",
    "svg": "image/svg+xml",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "tif": "image/tiff",
    "tiff": "image/tiff",
    "wav": "audio/wav",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "aac": "audio/aac",
    "m4a": "audio/mp4",
    "mov": "video/quicktime",
    "webm": "video/webm",
    "avi": "video/x-msvideo",
    "mkv": "video/x-matroska",
}


def get_format(key: str | None) -> FileFormat | None:
    """Return a known format by its stable key."""

    if not key:
        return None
    return next((item for item in _FORMATS if item.key == key), None)


def media_type_for(fmt: FileFormat, extension: str) -> str:
    return _MEDIA_TYPES.get(extension.lower(), fmt.media_type)


def supported_formats() -> dict[str, list[str]]:
    return {item.key: list(item.extensions) for item in _FORMATS}


def _zip_contains(data: bytes, marker: str) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValidationError("File content is not a valid Office/EPUB archive") from exc
    return marker in names or any(name.endswith(marker) for name in names)


def _media_compatible(media_type: str, fmt: FileFormat, extension: str) -> bool:
    normalized = media_type.split(";", 1)[0].strip().lower()
    if normalized in {"", "application/octet-stream", "binary/octet-stream"}:
        return True
    if normalized == media_type_for(fmt, extension):
        return True
    if fmt.family == "text":
        return normalized.startswith("text/") or normalized in {
            "application/json",
            "application/xml",
            "application/x-yaml",
            "application/x-ndjson",
        }
    return normalized.startswith(f"{fmt.family}/") or normalized.startswith(
        "application/"
    )


def detect_format(
    filename: str, data: bytes, media_type: str | None = None
) -> FileFormat:
    """Detect and validate the format of an uploaded file."""

    if not data:
        raise ValidationError("Uploaded file is empty")
    extension = PurePath(filename or "").suffix.lower().lstrip(".")
    if not extension:
        raise ValidationError("Uploaded file has no extension")
    fmt = next((item for item in _FORMATS if extension in item.extensions), None)
    if fmt is None:
        raise ValidationError(
            f"Unsupported file type '.{extension}'. "
            f"Supported formats: {', '.join(sorted(supported_formats()))}"
        )
    if fmt.signature is not None and not fmt.signature(data):
        raise ValidationError(f"File content does not match the '.{extension}' extension")
    if fmt.zip_marker is not None and not _zip_contains(data, fmt.zip_marker):
        raise ValidationError(f"File content is not a valid '.{extension}' document")
    if media_type and not _media_compatible(media_type, fmt, extension):
        raise ValidationError(f"Media type '{media_type}' does not match '.{extension}'")
    return fmt


__all__ = [
    "AUDIO",
    "DOCX",
    "EPUB",
    "HTML",
    "IMAGE",
    "LOCAL",
    "PDF",
    "SPREADSHEET",
    "TEXT",
    "TRANSCRIPTION",
    "VIDEO",
    "VISION",
    "FileFormat",
    "detect_format",
    "get_format",
    "media_type_for",
    "supported_formats",
]
