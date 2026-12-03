"""Document analysis contracts."""

from __future__ import annotations

from pydantic import Field

from app.schemas.common import ORMModel


class ExtractedPage(ORMModel):
    page: int = Field(ge=1)
    text: str
    character_count: int = Field(ge=0)


class DocumentAnalysis(ORMModel):
    page_count: int = Field(ge=0)
    extracted_chars: int = Field(ge=0)
    pages: list[ExtractedPage] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    segments_created: int = Field(ge=0)
    file_format: str = "pdf"
    analysis_mode: str = "local"
    warnings: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
