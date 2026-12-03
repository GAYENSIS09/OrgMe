"""Backward-compatible entry point for agent chat model construction.

The implementation now lives in :mod:`app.models`, alongside the provider
registry and routing policy. Existing imports keep working unchanged.
"""

from __future__ import annotations

from app.models.factory import build_model as _build_model

build_model = _build_model

__all__ = ["build_model"]
