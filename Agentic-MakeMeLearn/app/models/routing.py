"""Capability-based model routing with ordered provider fallbacks."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import TypeVar

from app.core.config import Settings
from app.models.fallbacks import FallbackPolicy, fallback_policy
from app.models.providers import (
    MODEL_SPECS,
    PROVIDERS,
    LLMProvider,
    ModelSpec,
    bare_model,
    resolve_api_base,
    resolve_api_key,
)
from app.observability import metrics

T = TypeVar("T")


class TaskKind(str, Enum):
    CHAT = "chat"
    TOOLS = "tools"
    VISION = "vision"
    TRANSCRIPTION = "transcription"


@dataclass(frozen=True)
class RoutingRequest:
    task: TaskKind = TaskKind.CHAT
    preferred_provider: str | None = None
    preferred_model: str | None = None
    exclude_providers: frozenset[str] = frozenset()
    max_latency_tier: int | None = None


@dataclass(frozen=True)
class ModelRoute:
    provider: LLMProvider
    spec: ModelSpec
    api_key: str
    api_base: str
    score: float
    reason: str

    @property
    def litellm_model(self) -> str:
        return self.spec.name

    @property
    def openai_model(self) -> str:
        return bare_model(self.spec.name)


class ModelRoutingError(RuntimeError):
    """Raised when no configured provider can serve a task."""


class ModelRouter:
    """Resolve the best available model and fall back on transient failures."""

    def __init__(
        self,
        settings: Settings,
        *,
        env: Mapping[str, str] | None = None,
        policy: FallbackPolicy | None = None,
        registry: Mapping[str, LLMProvider] | None = None,
        specs: tuple[ModelSpec, ...] | None = None,
    ) -> None:
        self.settings = settings
        self.env = env
        self.policy = policy or fallback_policy
        self.registry = registry or PROVIDERS
        self.specs = specs if specs is not None else MODEL_SPECS
        self._spec_order = {spec.name: index for index, spec in enumerate(self.specs)}

    def candidates(self, request: RoutingRequest) -> list[ModelRoute]:
        preferred_provider = request.preferred_provider or self.settings.model_provider
        preferred_model = request.preferred_model or self.settings.model_name
        routes: list[ModelRoute] = []

        for spec in self.specs:
            if request.task.value not in spec.capabilities:
                continue
            provider = self.registry.get(spec.provider_id)
            if provider is None or provider.id in request.exclude_providers:
                continue
            if self.policy.is_cooling_down(provider.id):
                continue
            if (
                request.max_latency_tier is not None
                and spec.latency_tier > request.max_latency_tier
            ):
                continue
            api_key = resolve_api_key(provider, self.settings, self.env)
            api_base = resolve_api_base(provider, self.settings, self.env)
            if not api_key or not api_base:
                continue

            score = (4 - spec.latency_tier) * 10 + provider.reliability * 20
            reason = f"{provider.id}:{spec.name} capability={request.task.value}"
            if preferred_provider == provider.id:
                score += 100
                reason += " preferred_provider"
            if preferred_model in {spec.name, bare_model(spec.name)}:
                score += 200
                reason += " preferred_model"
            if provider.id == "groq" and request.task in {TaskKind.CHAT, TaskKind.TOOLS}:
                score += 5  # verified low latency for interactive runs
            routes.append(
                ModelRoute(
                    provider=provider,
                    spec=spec,
                    api_key=api_key,
                    api_base=api_base,
                    score=score,
                    reason=reason,
                )
            )

        # Ties keep the catalogue order declared by the platform owner: the
        # first listed model (e.g. Gemini 3.6 before 3.5) wins.
        routes.sort(
            key=lambda item: (
                -item.score,
                item.provider.id,
                self._spec_order.get(item.spec.name, 0),
            )
        )
        return routes

    def resolve(self, request: RoutingRequest) -> ModelRoute | None:
        routes = self.candidates(request)
        if not routes:
            return None
        selected = routes[0]
        metrics.increment("model.route.selected")
        metrics.increment(f"model.route.selected.{selected.provider.id}")
        return selected

    def require(self, request: RoutingRequest) -> ModelRoute:
        route = self.resolve(request)
        if route is None:
            raise ModelRoutingError(
                f"No configured provider can serve task '{request.task.value}'"
            )
        return route

    def record_success(self, route: ModelRoute) -> None:
        self.policy.record_success(route.provider.id)
        metrics.increment(f"model.route.success.{route.provider.id}")

    def record_failure(self, route: ModelRoute, error: BaseException) -> None:
        self.policy.record_failure(route.provider.id, error)
        metrics.increment(f"model.route.failure.{route.provider.id}")

    async def call_with_fallback(
        self,
        request: RoutingRequest,
        operation: Callable[[ModelRoute], Awaitable[T]],
    ) -> tuple[ModelRoute, T]:
        """Run an async operation against candidates until one succeeds."""

        routes = self.candidates(request)
        if not routes:
            raise ModelRoutingError(
                f"No configured provider can serve task '{request.task.value}'"
            )
        last_error: BaseException | None = None
        failed_providers: set[str] = set()
        for index, route in enumerate(routes):
            if route.provider.id in failed_providers:
                continue
            try:
                result = await operation(route)
            # pylint: disable-next=broad-exception-caught
            except Exception as exc:  # noqa: BLE001 - failover across providers
                last_error = exc
                reason = self.policy.classify(exc)
                if reason not in {"bad_request", "model_not_found"}:
                    failed_providers.add(route.provider.id)
                self.record_failure(route, exc)
                continue
            self.record_success(route)
            metrics.increment("model.route.selected")
            return route, result
        assert last_error is not None  # at least one candidate was attempted
        raise ModelRoutingError(
            f"All providers failed for task '{request.task.value}': {last_error}"
        ) from last_error


__all__ = [
    "ModelRoute",
    "ModelRouter",
    "ModelRoutingError",
    "RoutingRequest",
    "TaskKind",
]
