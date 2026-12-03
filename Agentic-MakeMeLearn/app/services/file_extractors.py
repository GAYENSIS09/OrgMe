"""Local content extraction for text-based file families.

An extractor never writes to the database: it returns plain page-like units
that :class:`DocumentService` turns into user-scoped resource segments. Media
that cannot be read locally is flagged for a frontier model instead.
"""

from __future__ import annotations

import io
import re
import wave
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup

from app.schemas.document import ExtractedPage
from app.services.file_intake import (
    AUDIO,
    DOCX,
    EPUB,
    HTML,
    IMAGE,
    LOCAL,
    PDF,
    SPREADSHEET,
    TEXT,
    TRANSCRIPTION,
    VIDEO,
    VISION,
    FileFormat,
    media_type_for,
)

_CHARS_PER_UNIT = 6_000
_MAX_UNITS = 200
_MAX_DOCX_PARAGRAPHS = 5_000
_MAX_XLSX_ROWS = 2_000


@dataclass
class ExtractionResult:  # pylint: disable=too-many-instance-attributes
    """Local extraction output shared by every supported file family."""

    pages: list[ExtractedPage] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    needs_model: bool = False
    analysis_mode: str = LOCAL
    range_kind: str = "page"
    duration_seconds: int | None = None


def pages_from_text(text: str, *, limit: int = _CHARS_PER_UNIT) -> list[ExtractedPage]:
    """Split text into stable analysis units on line boundaries."""

    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    pages: list[ExtractedPage] = []
    start = 0
    while start < len(normalized) and len(pages) < _MAX_UNITS:
        end = min(start + limit, len(normalized))
        if end < len(normalized):
            newline = normalized.rfind("\n", start, end)
            if newline > start + limit // 2:
                end = newline
        chunk = normalized[start:end].strip()
        if chunk:
            pages.append(
                ExtractedPage(
                    page=len(pages) + 1,
                    text=chunk,
                    character_count=len(chunk),
                )
            )
        start = end
    return pages


def headings_from_text(text: str) -> list[str]:
    """Extract likely section headings from plain text."""

    candidates: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not 4 <= len(stripped) <= 120:
            continue
        if re.match(
            r"^(?:\d+(?:\.\d+)*\.?\s+|chapitre\s+|chapter\s+)", stripped, re.I
        ):
            candidates.append(stripped)
        elif stripped.isupper() and sum(char.isalpha() for char in stripped) >= 4:
            candidates.append(stripped.title())
        if len(candidates) >= 50:
            break
    return _dedupe(candidates)


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.casefold()
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _html_text(data: bytes) -> str:
    soup = BeautifulSoup(data, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n")


def _epub_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        documents = sorted(
            name
            for name in archive.namelist()
            if name.lower().endswith((".html", ".xhtml", ".htm"))
        )
        return "\n\n".join(
            _html_text(archive.read(name)) for name in documents[:_MAX_UNITS]
        )


def _docx_text(path: Path) -> tuple[str, dict]:
    # Parsers are imported lazily so unrelated uploads do not pay their cost.
    # pylint: disable-next=import-outside-toplevel
    from docx import Document

    document = Document(str(path))
    lines = [paragraph.text.strip() for paragraph in document.paragraphs]
    for table in document.tables[:50]:
        for row in table.rows[:200]:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells))
    kept = [line for line in lines[:_MAX_DOCX_PARAGRAPHS] if line]
    return "\n".join(kept), {"paragraph_count": len(kept)}


def _xlsx_text(path: Path) -> tuple[str, dict]:
    # pylint: disable-next=import-outside-toplevel
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet_names = [sheet.title for sheet in workbook.worksheets]
    pages: list[str] = []
    try:
        for sheet in workbook.worksheets:
            lines: list[str] = [f"Feuille : {sheet.title}"]
            for row in sheet.iter_rows(max_row=_MAX_XLSX_ROWS, values_only=True):
                values = [str(value) for value in row if value is not None]
                if values:
                    lines.append(" | ".join(values))
            pages.append("\n".join(lines))
    finally:
        workbook.close()
    return "\n\n".join(pages), {"sheet_names": sheet_names}


def _wav_duration(data: bytes) -> int | None:
    try:
        with wave.open(io.BytesIO(data), "rb") as audio:
            return round(audio.getnframes() / audio.getframerate())
    except (OSError, EOFError, wave.Error):
        return None


def _image_metadata(data: bytes) -> dict:
    # pylint: disable-next=import-outside-toplevel
    from PIL import Image

    with Image.open(io.BytesIO(data)) as image:
        return {"width": image.width, "height": image.height, "image_format": image.format}


# Each format has a distinct extraction path; early returns keep the branches
# independent and easier to audit.
# pylint: disable-next=too-many-return-statements
def extract_local(fmt: FileFormat, path: Path, data: bytes) -> ExtractionResult:
    """Extract everything available without calling an external model."""

    if fmt.key == PDF:
        # pylint: disable-next=import-outside-toplevel
        import pymupdf

        pages: list[ExtractedPage] = []
        with pymupdf.open(path) as document:
            for number in range(1, document.page_count + 1):
                page = document.load_page(number - 1)
                raw_text = page.get_text("text")
                text = (
                    raw_text if isinstance(raw_text, str) else ""
                ).strip()[:_CHARS_PER_UNIT]
                pages.append(
                    ExtractedPage(
                        page=number, text=text, character_count=len(text)
                    )
                )
        text = "\n".join(page.text for page in pages)
        return ExtractionResult(
            pages=pages,
            headings=headings_from_text(text)[:50],
            metadata={"page_count": len(pages)},
        )

    if fmt.key == TEXT:
        text = data.decode("utf-8-sig", errors="replace")
    elif fmt.key == HTML:
        text = _html_text(data)
    elif fmt.key == DOCX:
        text, extra = _docx_text(path)
        return ExtractionResult(
            pages=pages_from_text(text),
            headings=headings_from_text(text),
            metadata=extra,
        )
    elif fmt.key == SPREADSHEET:
        text, extra = _xlsx_text(path)
        return ExtractionResult(
            pages=pages_from_text(text),
            headings=headings_from_text(text),
            metadata=extra,
        )
    elif fmt.key == EPUB:
        text = _epub_text(data)
    elif fmt.key == IMAGE:
        return ExtractionResult(
            needs_model=True,
            analysis_mode=VISION,
            metadata=_image_metadata(data),
        )
    elif fmt.key == AUDIO:
        is_wav = "wav" in fmt.extensions
        return ExtractionResult(
            needs_model=True,
            analysis_mode=TRANSCRIPTION,
            range_kind="second",
            duration_seconds=_wav_duration(data) if is_wav else None,
            metadata={"audio_container": media_type_for(fmt, "wav" if is_wav else fmt.extension)},
        )
    elif fmt.key == VIDEO:
        return ExtractionResult(
            needs_model=True,
            analysis_mode=TRANSCRIPTION,
            range_kind="second",
            metadata={"video_container": fmt.media_type},
        )
    else:  # pragma: no cover - guarded by detect_format
        text = ""

    return ExtractionResult(
        pages=pages_from_text(text),
        headings=headings_from_text(text),
    )


__all__ = ["ExtractionResult", "extract_local", "headings_from_text", "pages_from_text"]
