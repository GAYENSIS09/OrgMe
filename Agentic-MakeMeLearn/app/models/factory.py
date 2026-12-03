"""Model construction on top of the provider registry and router.

Every model is created from a resolved :class:`ModelRoute`. There is no offline
or deterministic substitute: when no provider key is available, the factory
raises :class:`ModelUnavailableError` instead of returning a fake model. The
only way to bypass routing is an explicit ``override`` supplied by tests or by
an embedding application that already owns a real model client.
"""

from __future__ import annotations

from typing import Any

from pydantic import SecretStr

from app.core.config import Settings
from app.core.exceptions import ModelUnavailableError
from app.models.routing import (
    ModelRoute,
    ModelRouter,
    ModelRoutingError,
    RoutingRequest,
    TaskKind,
)


def create_chat_model(route: ModelRoute) -> Any:
    """Instantiate the provider-native client for a resolved route."""

    if route.provider.id == "gemini":
        # Gemini 3 requires thought signatures to round-trip with tool calls.
        # ChatOpenAI's OpenAI-compatible adapter drops Google's signature
        # metadata, so use LangChain's native Google integration here.
        # pylint: disable=import-outside-toplevel
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=route.openai_model,
            api_key=SecretStr(route.api_key),
            temperature=0,
            retries=0,
        )

    # Imported only when a real provider is selected so optional clients stay
    # optional for deployments that only use injected models.
    # pylint: disable-next=import-outside-toplevel
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=route.openai_model,
        api_key=SecretStr(route.api_key),
        base_url=route.api_base,
        temperature=0,
        # Fail over in the agent middleware instead of spending time retrying
        # a provider whose account quota may be exhausted for hours.
        max_retries=0,
    )


def _ordered_fallback_routes(
    routes: list[ModelRoute],
    primary: ModelRoute,
    reason: str = "unavailable",
) -> list[ModelRoute]:
    """Prefer a different provider before trying another model at one vendor."""

    alternatives = routes[1:]
    same_provider = [
        route for route in alternatives if route.provider.id == primary.provider.id
    ]
    other_providers = [
        route for route in alternatives if route.provider.id != primary.provider.id
    ]

    def spread_by_provider(items: list[ModelRoute]) -> list[ModelRoute]:
        first_by_provider: list[ModelRoute] = []
        remaining: list[ModelRoute] = []
        seen: set[str] = set()
        for route in items:
            if route.provider.id in seen:
                remaining.append(route)
            else:
                seen.add(route.provider.id)
                first_by_provider.append(route)
        return first_by_provider + remaining

    other_providers = spread_by_provider(other_providers)
    if reason in {"rate_limit", "auth"}:
        # Account quotas and invalid credentials affect every model on that
        # provider, so another model using the same key is not a real fallback.
        return other_providers
    if reason in {"bad_request", "model_not_found"}:
        # A model-specific incompatibility may be fixed by another model from
        # the same provider, so try that before leaving the provider.
        return same_provider + other_providers
    return other_providers + same_provider


def _routes(
    settings: Settings, task: TaskKind, router: ModelRouter | None
) -> list[ModelRoute]:
    active_router = router or ModelRouter(settings)
    routes = active_router.candidates(RoutingRequest(task=task))
    if not routes:
        raise ModelUnavailableError(
            f"Aucun fournisseur configuré ne peut exécuter la tâche '{task.value}'. "
            "Injectez un modèle explicite ou configurez une clé de provider."
        )
    return routes


def build_agent_models(
    settings: Settings,
    *,
    override: Any | None = None,
    task: TaskKind = TaskKind.TOOLS,
    router: ModelRouter | None = None,
) -> tuple[Any, list[Any]]:
    """Return the primary model and ordered fallbacks for an agent run."""

    if override is not None:
        return override, []
    routes = _routes(settings, task, router)
    primary = create_chat_model(routes[0])
    fallbacks = [
        create_chat_model(route)
        for route in _ordered_fallback_routes(routes, routes[0])
    ]
    return primary, fallbacks


def build_model(
    settings: Settings,
    *,
    override: Any | None = None,
    task: TaskKind = TaskKind.TOOLS,
    router: ModelRouter | None = None,
) -> Any:
    """Return only the primary model (backward-compatible helper)."""

    primary, _ = build_agent_models(
        settings, override=override, task=task, router=router
    )
    return primary


def build_fallback_middleware(
    settings: Settings,
    *,
    task: TaskKind = TaskKind.TOOLS,
    router: ModelRouter | None = None,
    override: Any | None = None,
) -> Any | None:
    """Build fallback middleware that emits explicit fallback feedback."""

    if override is not None:
        return None
    active_router = router or ModelRouter(settings)
    routes = active_router.candidates(RoutingRequest(task=task))
    if len(routes) < 2:
        return None

    # Imported only when at least two providers are available.
    # pylint: disable-next=import-outside-toplevel
    from langchain.agents.middleware.model_fallback import (
        ModelFallbackMiddleware,
        _sanitize_request_for_fallback,
    )
    from langgraph.errors import GraphBubbleUp

    fallback_routes = _ordered_fallback_routes(routes, routes[0])

    class FeedbackFallbackMiddleware(ModelFallbackMiddleware):
        """Provider-aware fallback with live status updates for the active run."""

        def __init__(self, *fallback_models: Any) -> None:
            super().__init__(*fallback_models)
            self._run_id: str | None = None
            self._on_status: Any | None = None
            self._route_by_model = {
                id(model): route
                for model, route in zip(self.models, fallback_routes, strict=True)
            }

        def bind_run(self, run_id: str, on_status: Any) -> None:
            self._run_id = run_id
            self._on_status = on_status

        async def awrap_model_call(self, request: Any, handler: Any) -> Any:
            try:
                return await handler(request)
            except GraphBubbleUp:
                raise
            except Exception as primary_error:  # noqa: BLE001 - fallback is provider-neutral
                last_error = primary_error
                primary_route = routes[0]
                reason = active_router.policy.classify(primary_error)
                active_router.record_failure(primary_route, primary_error)
                ordered_routes = _ordered_fallback_routes(
                    routes, primary_route, reason
                )
                model_by_route = {
                    (route.provider.id, route.spec.name): model
                    for model in self.models
                    for route in (self._route_by_model[id(model)],)
                }
                failed_providers: set[str] = set()
                if reason in {"rate_limit", "auth"}:
                    failed_providers.add(primary_route.provider.id)

                next_route = ordered_routes[0] if ordered_routes else None
                if self._on_status is not None:
                    await self._on_status(
                        "fallback",
                        run_id=self._run_id,
                        message=(
                            f"Quota ou erreur {primary_route.provider.id} ({reason}); "
                            f"basculement vers {next_route.provider.id}/"
                            f"{next_route.openai_model}."
                            if next_route
                            else f"{primary_route.provider.id} a échoué ({reason}) et aucun autre fournisseur n'est configuré."
                        ),
                        from_provider=primary_route.provider.id,
                        from_model=primary_route.openai_model,
                        to_provider=next_route.provider.id if next_route else None,
                        to_model=next_route.openai_model if next_route else None,
                        reason=reason,
                        error_type=type(primary_error).__name__,
                    )

                for fallback_route in ordered_routes:
                    if fallback_route.provider.id in failed_providers:
                        continue
                    fallback_model = model_by_route.get(
                        (fallback_route.provider.id, fallback_route.spec.name)
                    )
                    if fallback_model is None:
                        continue

                    fallback_request = _sanitize_request_for_fallback(
                        request, fallback_model
                    )
                    if self._on_status is not None:
                        await self._on_status(
                            "fallback",
                            run_id=self._run_id,
                            message=(
                                f"Essai de secours {fallback_route.provider.id}/"
                                f"{fallback_route.openai_model}."
                            ),
                            provider=fallback_route.provider.id,
                            model=fallback_route.openai_model,
                        )
                    try:
                        result = await handler(
                            fallback_request.override(model=fallback_model)
                        )
                    except GraphBubbleUp:
                        raise
                    except Exception as fallback_error:  # noqa: BLE001 - continue across providers
                        last_error = fallback_error
                        fallback_reason = active_router.policy.classify(
                            fallback_error
                        )
                        active_router.record_failure(
                            fallback_route, fallback_error
                        )
                        if fallback_reason in {"rate_limit", "auth"}:
                            failed_providers.add(fallback_route.provider.id)
                        if self._on_status is not None:
                            await self._on_status(
                                "fallback",
                                run_id=self._run_id,
                                message=(
                                    f"Échec de {fallback_route.provider.id}/"
                                    f"{fallback_route.openai_model}; essai du suivant."
                                ),
                                provider=fallback_route.provider.id,
                                model=fallback_route.openai_model,
                                reason=fallback_reason,
                                error_type=type(fallback_error).__name__,
                            )
                        continue

                    active_router.record_success(fallback_route)
                    if self._on_status is not None:
                        await self._on_status(
                            "fallback",
                            run_id=self._run_id,
                            message=(
                                f"Réponse reprise avec {fallback_route.provider.id}/"
                                f"{fallback_route.openai_model}."
                            ),
                            provider=fallback_route.provider.id,
                            model=fallback_route.openai_model,
                            recovered=True,
                        )
                    return result

                raise last_error

    return FeedbackFallbackMiddleware(
        *(create_chat_model(route) for route in fallback_routes)
    )


def route_for_multimodal(
    settings: Settings,
    task: TaskKind,
    *,
    preferred_model: str | None = None,
    router: ModelRouter | None = None,
) -> ModelRoute:
    """Resolve a vision or transcription route, failing instead of going offline."""

    active_router = router or ModelRouter(settings)
    try:
        return active_router.require(
            RoutingRequest(task=task, preferred_model=preferred_model)
        )
    except ModelRoutingError as exc:
        raise ModelUnavailableError(str(exc)) from exc


__all__ = [
    "build_agent_models",
    "build_fallback_middleware",
    "build_model",
    "create_chat_model",
    "route_for_multimodal",
]
