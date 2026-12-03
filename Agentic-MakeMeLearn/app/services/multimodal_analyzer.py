"""Frontier-model analysis for files with no local text layer.

Images are sent to a vision-capable chat model; audio and video are transcribed
through an OpenAI-compatible audio endpoint. Routes come from the shared
provider registry, so vision and speech use the same capability/latency policy
as agents, with automatic failover. When no model is configured the analyzer
fails explicitly; it never returns metadata-only content as if it were analysis.
"""

from __future__ import annotations

import asyncio
import base64
import shutil
import subprocess
import tempfile
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.exceptions import ModelAnalysisError, ModelUnavailableError
from app.models.routing import ModelRoute, ModelRouter, RoutingRequest, TaskKind
from app.services.file_intake import (
    TRANSCRIPTION,
    VISION,
    FileFormat,
    get_format,
    media_type_for,
)

_MAX_PDF_PAGES = 20
_PDF_DPI = 150

_ANALYSIS_PROMPT = (
    "Analyse ce document pour un parcours d'apprentissage. "
    "Retranscris le contenu utile en français en conservant la structure, "
    "les titres et les notions clés. Ne commente pas la demande."
)
_MODEL_REQUIRED = (
    "Analyse de contenu impossible : aucun fournisseur vision/transcription n'est "
    "configuré. Injectez un client ou configurez OPENAI_API_KEY, GEMINI_API_KEY, "
    "GROQ_API_KEY, NVIDIA_API_KEY, OPENROUTER_API_KEY ou CLOUDFLARE_API_KEY "
    "(avec CLOUDFLARE_ACCOUNT_ID) pour traiter ce format."
)


@dataclass(frozen=True)
class ModelAnalysis:
    text: str = ""
    warnings: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class MultimodalAnalyzer:
    """Small adapter around the routed OpenAI-compatible clients."""

    def __init__(
        self,
        settings: Settings,
        client: Any | None = None,
        *,
        router: ModelRouter | None = None,
        env: Mapping[str, str] | None = None,
    ) -> None:
        self.settings = settings
        self._client = client
        self._router = router or ModelRouter(settings, env=env)
        self._clients: dict[str, Any] = {}

    @property
    def available(self) -> bool:
        if self._client is not None:
            return True
        return any(
            self._router.resolve(RoutingRequest(task=task)) is not None
            for task in (TaskKind.VISION, TaskKind.TRANSCRIPTION)
        )

    def _client_for(self, route: ModelRoute) -> Any:
        key = route.spec.name
        if key not in self._clients:
            from openai import AsyncOpenAI  # pylint: disable=import-outside-toplevel

            self._clients[key] = AsyncOpenAI(
                api_key=route.api_key, base_url=route.api_base
            )
        return self._clients[key]

    async def _call_model(
        self,
        request: RoutingRequest,
        operation: Callable[[Any, ModelRoute | None], Awaitable[ModelAnalysis]],
    ) -> ModelAnalysis:
        """Run an operation, trying the next routed provider on failure."""

        if self._client is not None:
            return await operation(self._client, None)

        async def invoke(route: ModelRoute) -> ModelAnalysis:
            return await operation(self._client_for(route), route)

        _, result = await self._router.call_with_fallback(request, invoke)
        return result

    def _request_for(self, fmt: FileFormat) -> tuple[TaskKind, RoutingRequest] | None:
        if fmt.modality == VISION:
            task = TaskKind.VISION
            preferred = self.settings.vision_model or self.settings.model_name
        elif fmt.modality == TRANSCRIPTION:
            task = TaskKind.TRANSCRIPTION
            preferred = self.settings.transcription_model
        else:
            return None
        return task, RoutingRequest(task=task, preferred_model=preferred)

    async def analyze(
        self, fmt: FileFormat, path: Path, *, extension: str | None = None
    ) -> ModelAnalysis:
        """Return model-produced text, failing explicitly when no model is usable."""

        configured = self._request_for(fmt)
        if configured is None:
            raise ModelAnalysisError(
                f"Modality '{fmt.modality}' is not analysable"
            )
        task, request = configured
        if self._client is None and self._router.resolve(request) is None:
            raise ModelUnavailableError(_MODEL_REQUIRED)

        try:
            if task is TaskKind.VISION:
                return await self._call_model(
                    request,
                    lambda client, route: self._analyze_vision(
                        client, route, fmt, path, extension
                    ),
                )
            return await self._call_model(
                request,
                lambda client, route: self._analyze_audio(
                    client, route, fmt, path, extension
                ),
            )
        except ModelUnavailableError:
            raise
        # pylint: disable-next=broad-exception-caught
        except Exception as exc:  # noqa: BLE001 - failover errors are wrapped for the API
            raise ModelAnalysisError(
                f"Analyse par modèle impossible : {exc}"
            ) from exc

    @staticmethod
    def _render_pdf_pages(
        path: Path, directory: Path, *, max_pages: int, dpi: int
    ) -> list[Path]:
        """Rasterise PDF pages into PNGs so vision models can read scans."""

        import pymupdf  # pylint: disable=import-outside-toplevel

        images: list[Path] = []
        zoom = dpi / 72
        with pymupdf.open(path) as document:
            for number in range(min(document.page_count, max_pages)):
                page = document.load_page(number)
                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(zoom, zoom), alpha=False
                )
                output = directory / f"page-{number + 1:03d}.png"
                pixmap.save(str(output))
                images.append(output)
        return images

    async def analyze_pdf(
        self, path: Path, *, max_pages: int = _MAX_PDF_PAGES, dpi: int = _PDF_DPI
    ) -> ModelAnalysis:
        """Read a scanned PDF by sending rendered pages to a vision model."""

        request = RoutingRequest(
            task=TaskKind.VISION,
            preferred_model=self.settings.vision_model or self.settings.model_name,
        )
        if self._client is None and self._router.resolve(request) is None:
            raise ModelUnavailableError(_MODEL_REQUIRED)

        image_format = get_format("image")
        if image_format is None:  # pragma: no cover - built-in format
            raise ModelAnalysisError("Image format is not available")

        try:
            with tempfile.TemporaryDirectory() as directory:
                images = await asyncio.to_thread(
                    self._render_pdf_pages,
                    path,
                    Path(directory),
                    max_pages=max_pages,
                    dpi=dpi,
                )
                chunks: list[str] = []
                warnings: list[str] = []
                metadata: dict = {"pdf_pages_analyzed": len(images)}
                for number, image in enumerate(images, start=1):
                    result = await self.analyze(
                        image_format, image, extension="png"
                    )
                    warnings.extend(result.warnings)
                    metadata.update(result.metadata)
                    if result.text:
                        chunks.append(f"Page {number} : {result.text}")
                metadata["pdf_pages_analyzed"] = len(images)
                return ModelAnalysis(
                    text="\n\n".join(chunks).strip(),
                    warnings=warnings,
                    metadata=metadata,
                )
        except ModelUnavailableError:
            raise
        # pylint: disable-next=broad-exception-caught
        except Exception as exc:  # noqa: BLE001 - surface OCR failures to the caller
            raise ModelAnalysisError(f"Analyse OCR impossible : {exc}") from exc

    async def _analyze_vision(
        self,
        client: Any,
        route: ModelRoute | None,
        fmt: FileFormat,
        path: Path,
        extension: str | None,
    ) -> ModelAnalysis:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        media_type = media_type_for(fmt, extension or fmt.extension)
        model = route.openai_model if route else (
            self.settings.vision_model or self.settings.model_name or "gpt-4o-mini"
        )
        response = await client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": _ANALYSIS_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{media_type};base64,{encoded}"
                            },
                        },
                    ],
                }
            ],
        )
        text = response.choices[0].message.content or ""
        return ModelAnalysis(
            text=text.strip(),
            metadata={
                "model": model,
                "provider": route.provider.id if route else "configured",
            },
        )

    async def _analyze_audio(
        self,
        client: Any,
        route: ModelRoute | None,
        fmt: FileFormat,
        path: Path,
        extension: str | None,
    ) -> ModelAnalysis:
        if fmt.key == "video":
            filename, payload, media_type = await asyncio.to_thread(
                self._extract_video_audio, path
            )
        else:
            suffix = extension or fmt.extension
            filename = f"document.{suffix}"
            payload = path.read_bytes()
            media_type = media_type_for(fmt, suffix)
        model = route.openai_model if route else self.settings.transcription_model
        response = await client.audio.transcriptions.create(
            model=model,
            file=(filename, payload, media_type),
        )
        text = response if isinstance(response, str) else getattr(response, "text", "")
        return ModelAnalysis(
            text=str(text or "").strip(),
            metadata={
                "transcription_model": model,
                "provider": route.provider.id if route else "configured",
            },
        )

    @staticmethod
    def _extract_video_audio(path: Path) -> tuple[str, bytes, str]:
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg is None:
            raise RuntimeError("ffmpeg is required to transcribe video files")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "audio.wav"
            command = [
                ffmpeg,
                "-nostdin",
                "-loglevel",
                "error",
                "-i",
                str(path),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                str(output),
            ]
            result = subprocess.run(command, capture_output=True, check=False)
            if result.returncode != 0:
                raise RuntimeError("Could not extract audio from the video file")
            return "audio.wav", output.read_bytes(), "audio/wav"


__all__ = ["ModelAnalysis", "MultimodalAnalyzer"]
