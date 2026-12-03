"""Failure-aware cooldowns used by the model router."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class Cooldown:
    provider_id: str
    until: float
    reason: str


class FallbackPolicy:
    """Track temporary provider failures so routing avoids hot failures.

    An auth error cools a provider much longer than a timeout: retrying a bad
    key on every request only wastes latency and produces noisy logs.
    """

    def __init__(
        self,
        *,
        clock=time.monotonic,
        cooldown_seconds: float = 60.0,
        auth_cooldown_seconds: float = 300.0,
        # Daily token quota responses can stay blocked far longer than the
        # usual per-minute burst window. Cool the provider long enough for the
        # reported retry window to pass instead of immediately selecting it
        # again on the next run.
        rate_limit_cooldown_seconds: float = 900.0,
    ) -> None:
        self._clock = clock
        self._cooldown_seconds = cooldown_seconds
        self._auth_cooldown_seconds = auth_cooldown_seconds
        self._rate_limit_cooldown_seconds = rate_limit_cooldown_seconds
        self._cooldowns: dict[str, Cooldown] = {}

    @staticmethod
    def classify(error: BaseException) -> str:
        status = getattr(error, "status_code", None)
        if status in {401, 403}:
            return "auth"
        if status == 429:
            return "rate_limit"
        if status == 400:
            return "bad_request"
        if status == 404:
            return "model_not_found"
        if status in {410, 502, 503, 504}:
            return "unavailable"
        message = str(error).lower()
        if any(token in message for token in ("unauthorized", "invalid api key", "401", "403")):
            return "auth"
        if any(token in message for token in ("rate limit", "quota", "429")):
            return "rate_limit"
        if any(token in message for token in ("bad request", "invalid request", "400")):
            return "bad_request"
        if any(token in message for token in ("model not found", "404")):
            return "model_not_found"
        if any(token in message for token in ("unavailable", "503", "502", "504")):
            return "unavailable"
        if any(token in message for token in ("timeout", "timed out")):
            return "timeout"
        return "server"

    def record_failure(self, provider_id: str, error: BaseException) -> Cooldown:
        reason = self.classify(error)
        if reason == "auth":
            duration = self._auth_cooldown_seconds
        elif reason == "rate_limit":
            duration = self._rate_limit_cooldown_seconds
        elif reason == "timeout":
            duration = min(self._cooldown_seconds, 30.0)
        elif reason in {"bad_request", "model_not_found"}:
            duration = min(self._cooldown_seconds, 15.0)
        elif reason == "unavailable":
            duration = min(self._cooldown_seconds, 45.0)
        else:
            duration = self._cooldown_seconds
        cooldown = Cooldown(provider_id, self._clock() + duration, reason)
        self._cooldowns[provider_id] = cooldown
        return cooldown

    def record_success(self, provider_id: str) -> None:
        self._cooldowns.pop(provider_id, None)

    def is_cooling_down(self, provider_id: str) -> bool:
        cooldown = self._cooldowns.get(provider_id)
        return cooldown is not None and cooldown.until > self._clock()

    def active(self) -> dict[str, str]:
        now = self._clock()
        return {
            provider_id: cooldown.reason
            for provider_id, cooldown in self._cooldowns.items()
            if cooldown.until > now
        }

    def reset(self) -> None:
        self._cooldowns.clear()


fallback_policy = FallbackPolicy()

__all__ = ["Cooldown", "FallbackPolicy", "fallback_policy"]
