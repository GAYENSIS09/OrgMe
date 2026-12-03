"""Provider registry, routing and model construction."""

from app.models.factory import (
    build_agent_models,
    build_fallback_middleware,
    build_model,
    create_chat_model,
    route_for_multimodal,
)
from app.models.fallbacks import Cooldown, FallbackPolicy, fallback_policy
from app.models.providers import (
    CHAT,
    MODEL_SPECS,
    PROVIDERS,
    TOOLS,
    TRANSCRIPTION,
    VISION,
    LLMProvider,
    ModelSpec,
    provider_for,
    resolve_api_base,
    resolve_api_key,
)
from app.models.routing import (
    ModelRoute,
    ModelRouter,
    ModelRoutingError,
    RoutingRequest,
    TaskKind,
)

__all__ = [
    "CHAT",
    "MODEL_SPECS",
    "PROVIDERS",
    "TOOLS",
    "TRANSCRIPTION",
    "VISION",
    "Cooldown",
    "FallbackPolicy",
    "LLMProvider",
    "ModelRoute",
    "ModelRouter",
    "ModelRoutingError",
    "ModelSpec",
    "RoutingRequest",
    "TaskKind",
    "build_agent_models",
    "build_fallback_middleware",
    "build_model",
    "create_chat_model",
    "fallback_policy",
    "provider_for",
    "resolve_api_base",
    "resolve_api_key",
    "route_for_multimodal",
]
