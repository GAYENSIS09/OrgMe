"""Lightweight run tracing with explicit span lifecycle."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Span:
    name: str
    run_id: str
    started_at: datetime
    ended_at: datetime | None = None
    metadata: dict = field(default_factory=dict)


class RunTracer:
    def __init__(self) -> None:
        self.spans: list[Span] = []

    def start(self, name: str, run_id: str, **metadata: object) -> Span:
        span = Span(
            name=name,
            run_id=run_id,
            started_at=datetime.now(timezone.utc),
            metadata=dict(metadata),
        )
        self.spans.append(span)
        return span

    def finish(self, span: Span) -> Span:
        span.ended_at = datetime.now(timezone.utc)
        return span

    def for_run(self, run_id: str) -> list[Span]:
        return [span for span in self.spans if span.run_id == run_id]


run_tracer = RunTracer()

__all__ = ["RunTracer", "Span", "run_tracer"]
