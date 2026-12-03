from __future__ import annotations

import pytest
from langchain_openai import ChatOpenAI

from app.core.config import Settings
from app.core.exceptions import ModelUnavailableError
from app.models.factory import (
    build_agent_models,
    build_fallback_middleware,
    build_model,
)
from app.models.fallbacks import FallbackPolicy
from app.models.providers import PROVIDERS, resolve_api_base
from app.models.routing import ModelRouter, RoutingRequest, TaskKind


def _keys_settings(settings: Settings) -> Settings:
    return settings.model_copy(
        update={
            "openai_api_key": None,
            "gemini_api_key": None,
            "groq_api_key": None,
            "nvidia_api_key": None,
            "openrouter_api_key": None,
            "cloudflare_api_key": None,
            "cloudflare_account_id": None,
            "model_provider": None,
            "model_name": None,
            "vision_model": None,
            "transcription_model": "whisper-1",
        }
    )


def test_registry_contains_only_verified_models():
    assert PROVIDERS["groq"].models == (
        "groq/openai/gpt-oss-120b",
        "groq/openai/gpt-oss-20b",
    )
    assert PROVIDERS["nvidia"].models == (
        "openai/nvidia/nemotron-3-super-120b-a12b",
    )
    assert PROVIDERS["cloudflare"].models == (
        "cloudflare/@cf/google/gemma-4-26b-a4b-it",
    )
    assert all(
        "ultra" not in model.lower()
        for provider in PROVIDERS.values()
        for model in provider.models
    )


def test_router_prefers_selected_provider_and_filters_capabilities(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean, env={"GEMINI_API_KEY": "gemini-key", "OPENAI_API_KEY": "openai-key"}
    )

    route = router.require(
        RoutingRequest(task=TaskKind.TOOLS, preferred_provider="gemini")
    )
    assert route.provider.id == "gemini"
    assert route.openai_model == "gemini-3.6-flash"
    assert route.api_base.startswith("https://generativelanguage.googleapis.com")

    transcription = router.require(RoutingRequest(task=TaskKind.TRANSCRIPTION))
    assert transcription.openai_model == "whisper-1"

    vision_only = ModelRouter(clean, env={"GEMINI_API_KEY": "gemini-key"})
    assert vision_only.resolve(RoutingRequest(task=TaskKind.TRANSCRIPTION)) is None


def test_failed_provider_cools_down_and_router_falls_back(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean,
        env={
            "GROQ_API_KEY": "groq-key",
            "GEMINI_API_KEY": "gemini-key",
            "OPENAI_API_KEY": "openai-key",
        },
        policy=FallbackPolicy(clock=lambda: 100.0),
    )
    request = RoutingRequest(task=TaskKind.CHAT, preferred_provider="groq")
    first = router.require(request)
    assert first.provider.id == "groq"

    router.record_failure(first, RuntimeError("429 rate limit"))
    assert router.policy.is_cooling_down("groq")

    second = router.require(request)
    assert second.provider.id != "groq"
    assert router.policy.active()["groq"] == "rate_limit"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, "bad_request"),
        (404, "model_not_found"),
        (429, "rate_limit"),
        (410, "unavailable"),
        (503, "unavailable"),
        (401, "auth"),
    ],
)
def test_fallback_policy_classifies_provider_errors(status, expected):
    error = RuntimeError(f"HTTP {status}")
    error.status_code = status
    assert FallbackPolicy.classify(error) == expected


async def test_400_switches_models_before_switching_provider(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean,
        env={"GEMINI_API_KEY": "gemini-key", "GROQ_API_KEY": "groq-key"},
        policy=FallbackPolicy(clock=lambda: 0.0),
    )
    attempted: list[str] = []

    async def operation(route):
        attempted.append(route.spec.name)
        if route.provider.id == "gemini":
            error = RuntimeError("Bad Request")
            error.status_code = 400
            raise error
        return route.spec.name

    route, result = await router.call_with_fallback(
        RoutingRequest(
            task=TaskKind.CHAT,
            preferred_provider="gemini",
        ),
        operation,
    )
    assert attempted[0:2] == [
        "gemini/gemini-3.6-flash",
        "gemini/gemini-3.5-flash",
    ]
    assert route.provider.id == "groq"
    assert result.startswith("groq/")


async def test_call_with_fallback_retries_the_next_provider(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean,
        env={"GROQ_API_KEY": "groq-key", "GEMINI_API_KEY": "gemini-key"},
        policy=FallbackPolicy(clock=lambda: 0.0),
    )
    request = RoutingRequest(task=TaskKind.CHAT, preferred_provider="groq")
    attempted: list[str] = []

    async def operation(route):
        attempted.append(route.provider.id)
        if route.provider.id == "groq":
            raise RuntimeError("temporary failure")
        return route.spec.name

    route, result = await router.call_with_fallback(request, operation)
    assert attempted == ["groq", "gemini"]
    assert route.provider.id == "gemini"
    assert result == "gemini/gemini-3.6-flash"


def test_cloudflare_account_id_is_injected_into_base_url(settings):
    clean = _keys_settings(settings)
    provider = PROVIDERS["cloudflare"]
    assert resolve_api_base(provider, env={}) is None
    assert (
        resolve_api_base(
            provider, env={"CLOUDFLARE_ACCOUNT_ID": "account-42"}
        )
        == "https://api.cloudflare.com/client/v4/accounts/account-42/ai/v1"
    )

    router = ModelRouter(
        clean,
        env={
            "CLOUDFLARE_API_KEY": "cloudflare-key",
            "CLOUDFLARE_ACCOUNT_ID": "account-42",
        },
    )
    route = router.require(
        RoutingRequest(task=TaskKind.CHAT, preferred_provider="cloudflare")
    )
    assert "account-42" in route.api_base


def test_factory_fails_without_provider_keys(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(clean, env={})

    with pytest.raises(ModelUnavailableError):
        build_agent_models(clean, router=router)
    with pytest.raises(ModelUnavailableError):
        build_model(clean, router=router)
    assert build_fallback_middleware(clean, router=router) is None


def test_factory_accepts_an_explicit_injected_model(settings):
    clean = _keys_settings(settings)
    injected = object()
    primary, fallbacks = build_agent_models(clean, override=injected)

    assert primary is injected
    assert fallbacks == []


def test_factory_builds_routed_chat_models_with_fallback_middleware(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean,
        env={
            "GROQ_API_KEY": "groq-key",
            "GEMINI_API_KEY": "gemini-key",
            "NVIDIA_API_KEY": "nvidia-key",
        },
        policy=FallbackPolicy(clock=lambda: 0.0),
    )
    primary, fallbacks = build_agent_models(clean, router=router)

    assert isinstance(primary, ChatOpenAI)
    assert primary.model == "openai/gpt-oss-120b"
    assert "groq" in str(primary.openai_api_base)
    assert fallbacks and isinstance(fallbacks[0], ChatOpenAI)

    middleware = build_fallback_middleware(clean, router=router)
    assert middleware is not None
    assert middleware.models


async def test_feedback_fallback_middleware_reports_retries(settings):
    clean = _keys_settings(settings)
    router = ModelRouter(
        clean,
        env={"GROQ_API_KEY": "groq-key", "GEMINI_API_KEY": "gemini-key"},
    )
    middleware = build_fallback_middleware(clean, router=router)
    assert middleware is not None

    events: list[tuple[str, dict]] = []

    async def on_status(event_type, *, run_id=None, **data):
        events.append((event_type, {"run_id": run_id, **data}))

    middleware.bind_run("run-123", on_status)

    class Request:
        def __init__(self):
            self.model_settings = {}
            self.system_message = None
            self.messages = []
            self.tools = []

        def override(self, **changes):
            return self

    calls = 0

    async def handler(_request):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("provider unavailable")
        return "fallback-response"

    result = await middleware.awrap_model_call(Request(), handler)

    assert result == "fallback-response"
    assert calls == 2
    assert [event[0] for event in events] == ["fallback", "fallback"]
    assert events[0][1]["run_id"] == "run-123"


@pytest.mark.parametrize(
    "task,config_key,expected_model",
    [
        (TaskKind.VISION, "vision_model", "gemini-3.6-flash"),
        (TaskKind.TRANSCRIPTION, "transcription_model", "whisper-1"),
    ],
)
def test_multimodal_preferences_are_honored(settings, task, config_key, expected_model):
    clean = _keys_settings(settings).model_copy(
        update={
            config_key: (
                "gemini/gemini-3.6-flash" if task is TaskKind.VISION else "whisper-1"
            )
        }
    )
    router = ModelRouter(
        clean,
        env={"GEMINI_API_KEY": "gemini-key", "OPENAI_API_KEY": "openai-key"},
    )
    preferred = getattr(clean, config_key)
    route = router.require(
        RoutingRequest(task=task, preferred_model=preferred)
    )
    assert route.openai_model == expected_model
