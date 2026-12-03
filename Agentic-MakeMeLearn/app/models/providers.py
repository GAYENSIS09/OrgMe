"""Verified OpenAI-compatible providers and their model catalogue.

Keys are read from the process environment (or the matching ``Settings``
field) at resolution time. This module never opens a ``.env`` file.

The registry intentionally keeps only models that were verified against the
live APIs. Latency/reliability metadata is used by the router: notably the
550B NVIDIA model is excluded because of 6-44 s observed latencies.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping

CHAT = "chat"
TOOLS = "tools"
VISION = "vision"
TRANSCRIPTION = "transcription"


@dataclass(frozen=True)
class LLMProvider:
    id: str
    api_key_env: str
    base_url: str
    models: tuple[str, ...]
    litellm_api_base: str | None = None
    transcription_models: tuple[str, ...] = ()
    account_id_env: str | None = None
    latency_tier: int = 2  # 1 = fast, 2 = medium, 3 = slow
    reliability: float = 0.9


# Exact catalogue requested by the platform owner. Comments preserve the
# verification notes so dead models do not silently come back.
PROVIDERS: dict[str, LLMProvider] = {
    "gemini": LLMProvider(
        id="gemini",
        api_key_env="GEMINI_API_KEY",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        models=(
            "gemini/gemini-3.6-flash",
            "gemini/gemini-3.5-flash",
        ),
        latency_tier=1,
        reliability=0.95,
    ),
    "groq": LLMProvider(
        id="groq",
        api_key_env="GROQ_API_KEY",
        base_url="https://api.groq.com/openai/v1",
        # Verified live (2026): gpt-oss-120b and gpt-oss-20b. The previously
        # listed qwen3.6-27b / compound-mini return NotFound on this API.
        models=(
            "groq/openai/gpt-oss-120b",
            "groq/openai/gpt-oss-20b",
        ),
        latency_tier=1,
        reliability=0.85,  # fast, but rate-limits under burst traffic
    ),
    "nvidia": LLMProvider(
        id="nvidia",
        api_key_env="NVIDIA_API_KEY",
        base_url="https://integrate.api.nvidia.com/v1",
        # The legacy nvidia_nim/ endpoint is closed on recent accounts
        # (404 "Function not found for account"). Route through the OpenAI-
        # compatible integrate API instead. nemotron-3-super responds in
        # 1-2 s; ULTRA-550B (6-44 s), lightning, kimi-k3 and deepseek-v4-pro
        # are deliberately excluded from the registry.
        litellm_api_base="https://integrate.api.nvidia.com/v1",
        models=("openai/nvidia/nemotron-3-super-120b-a12b",),
        latency_tier=2,
        reliability=0.9,
    ),
    "openrouter": LLMProvider(
        id="openrouter",
        api_key_env="OPENROUTER_API_KEY",
        base_url="https://openrouter.ai/api/v1",
        # claude-3.5-sonnet no longer has an endpoint there (NotFound).
        models=(
            "openrouter/meta-llama/llama-3.3-70b-instruct",
            "openrouter/openai/gpt-4o-mini",
        ),
        latency_tier=2,
        reliability=0.9,
    ),
    "cloudflare": LLMProvider(
        id="cloudflare",
        api_key_env="CLOUDFLARE_API_KEY",
        # Workers AI requires the account id in the path; it is injected from
        # CLOUDFLARE_ACCOUNT_ID when the route is resolved.
        base_url="https://api.cloudflare.com/client/v4/accounts/ACCOUNT_ID/ai/v1",
        # Only gemma-4-26b is currently served (verified); llama-3.3-70b is
        # gone ("No such model").
        models=("cloudflare/@cf/google/gemma-4-26b-a4b-it",),
        account_id_env="CLOUDFLARE_ACCOUNT_ID",
        latency_tier=1,
        reliability=0.8,
    ),
    # Kept for backward compatibility with OPENAI_API_KEY deployments and as
    # the default speech-to-text endpoint (whisper-1).
    "openai": LLMProvider(
        id="openai",
        api_key_env="OPENAI_API_KEY",
        base_url="https://api.openai.com/v1",
        models=("openai/gpt-4o-mini",),
        transcription_models=("openai/whisper-1",),
        latency_tier=1,
        reliability=0.95,
    ),
}


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider_id: str
    capabilities: frozenset[str]
    latency_tier: int
    cost_tier: int
    context_window: int


_CAPABILITIES: dict[str, frozenset[str]] = {
    "gemini/gemini-3.6-flash": frozenset({CHAT, TOOLS, VISION}),
    "gemini/gemini-3.5-flash": frozenset({CHAT, TOOLS, VISION}),
    "groq/openai/gpt-oss-120b": frozenset({CHAT, TOOLS}),
    "groq/openai/gpt-oss-20b": frozenset({CHAT, TOOLS}),
    "openai/nvidia/nemotron-3-super-120b-a12b": frozenset({CHAT, TOOLS}),
    "openrouter/meta-llama/llama-3.3-70b-instruct": frozenset({CHAT, TOOLS}),
    "openrouter/openai/gpt-4o-mini": frozenset({CHAT, TOOLS, VISION}),
    "cloudflare/@cf/google/gemma-4-26b-a4b-it": frozenset({CHAT, TOOLS}),
    "openai/gpt-4o-mini": frozenset({CHAT, TOOLS, VISION}),
    "openai/whisper-1": frozenset({TRANSCRIPTION}),
}

_CONTEXT: dict[str, int] = {
    "gemini/gemini-3.6-flash": 1_000_000,
    "gemini/gemini-3.5-flash": 1_000_000,
    "groq/openai/gpt-oss-120b": 131_072,
    "groq/openai/gpt-oss-20b": 131_072,
    "openai/nvidia/nemotron-3-super-120b-a12b": 128_000,
    "openrouter/meta-llama/llama-3.3-70b-instruct": 131_072,
    "openrouter/openai/gpt-4o-mini": 128_000,
    "cloudflare/@cf/google/gemma-4-26b-a4b-it": 8_192,
    "openai/gpt-4o-mini": 128_000,
    "openai/whisper-1": 0,
}


def _build_specs() -> tuple[ModelSpec, ...]:
    specs: list[ModelSpec] = []
    for provider in PROVIDERS.values():
        for name in (*provider.models, *provider.transcription_models):
            specs.append(
                ModelSpec(
                    name=name,
                    provider_id=provider.id,
                    capabilities=_CAPABILITIES.get(name, frozenset({CHAT, TOOLS})),
                    latency_tier=provider.latency_tier,
                    cost_tier=1 if provider.latency_tier == 1 else 2,
                    context_window=_CONTEXT.get(name, 32_000),
                )
            )
    return tuple(specs)


MODEL_SPECS: tuple[ModelSpec, ...] = _build_specs()


def provider_for(model_name: str) -> LLMProvider | None:
    """Return the provider encoded in a LiteLLM-style model name."""

    return PROVIDERS.get(model_name.split("/", 1)[0])


def bare_model(model_name: str) -> str:
    """Return the model id expected by an OpenAI-compatible endpoint."""

    return model_name.split("/", 1)[-1]


def resolve_api_key(
    provider: LLMProvider,
    settings: Any | None = None,
    env: Mapping[str, str] | None = None,
) -> str | None:
    """Read a provider key without ever loading a local secrets file."""

    source = env if env is not None else os.environ
    value = source.get(provider.api_key_env)
    if value:
        return value
    if settings is not None:
        configured = getattr(settings, provider.api_key_env.lower(), None)
        if configured:
            return str(configured)
    return None


def resolve_api_base(
    provider: LLMProvider,
    settings: Any | None = None,
    env: Mapping[str, str] | None = None,
) -> str | None:
    """Return a usable base URL, substituting Cloudflare's account id."""

    source = env if env is not None else os.environ
    if provider.account_id_env:
        account_id = source.get(provider.account_id_env)
        if not account_id and settings is not None:
            configured = getattr(settings, provider.account_id_env.lower(), None)
            account_id = str(configured) if configured else None
        if not account_id:
            return None
        return provider.base_url.replace("ACCOUNT_ID", account_id)
    return provider.litellm_api_base or provider.base_url


def litellm_api_base(provider: LLMProvider) -> str:
    return provider.litellm_api_base or provider.base_url


__all__ = [
    "CHAT",
    "MODEL_SPECS",
    "PROVIDERS",
    "TOOLS",
    "TRANSCRIPTION",
    "VISION",
    "LLMProvider",
    "ModelSpec",
    "bare_model",
    "litellm_api_base",
    "provider_for",
    "resolve_api_base",
    "resolve_api_key",
]
