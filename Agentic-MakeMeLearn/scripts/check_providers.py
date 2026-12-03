"""Optional, non-destructive provider check.

This script exists to make provider claims verifiable on demand:

    python scripts/check_providers.py                # list env-configured keys only
    python scripts/check_providers.py --check        # one minimal chat call per provider
    python scripts/check_providers.py --skip         # always no-op, exit 0
    SKIP_PROVIDER_CHECK=1 python scripts/check_providers.py --check

Guarantees:
- reads ONLY ``os.environ`` (never ``.env`` and never ``Settings``);
- performs a network call only with ``--check`` and only for a provider whose
  key is explicitly present in the process environment;
- never writes files, changes state or prints a key;
- is skippable via ``--skip`` or ``SKIP_PROVIDER_CHECK=1`` (CI-friendly).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

# Allow `python scripts/check_providers.py` from the repository root without
# requiring PYTHONPATH to be set manually.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.models.providers import (  # noqa: E402
    PROVIDERS,
    bare_model,
    resolve_api_base,
    resolve_api_key,
)

_SKIP_VALUES = {"1", "true", "yes", "on"}


def _selected_provider_ids(value: str | None) -> list[str]:
    if not value:
        return list(PROVIDERS)
    selected = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [item for item in selected if item not in PROVIDERS]
    if unknown:
        raise ValueError(f"unknown provider(s): {', '.join(unknown)}")
    return selected


def _chat_probe(api_base: str, api_key: str, model: str, timeout: float) -> int:
    """Send one tiny OpenAI-compatible chat request and return its HTTP status."""

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 1,
    }
    request = urllib.request.Request(
        f"{api_base.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return int(response.status)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="perform one minimal chat call for every env-configured provider",
    )
    parser.add_argument(
        "--skip",
        action="store_true",
        help="do nothing and exit successfully",
    )
    parser.add_argument(
        "--providers",
        help="comma-separated provider ids (default: all registered providers)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="per-request timeout in seconds (default: 5)",
    )
    args = parser.parse_args(argv)

    if args.skip or os.environ.get("SKIP_PROVIDER_CHECK", "").lower() in _SKIP_VALUES:
        print("provider check skipped")
        return 0

    try:
        provider_ids = _selected_provider_ids(args.providers)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    configured: list[SimpleNamespace] = []
    for provider_id in provider_ids:
        provider = PROVIDERS[provider_id]
        api_key = resolve_api_key(provider, env=os.environ)
        if not api_key:
            print(f"{provider_id}: SKIP (no key in environment)")
            continue
        api_base = resolve_api_base(provider, env=os.environ)
        if not api_base:
            print(f"{provider_id}: SKIP (missing account id in environment)")
            continue
        configured.append(
            SimpleNamespace(
                provider_id=provider_id,
                api_base=api_base,
                api_key=api_key,
                model=bare_model(provider.models[0]),
            )
        )
        if not args.check:
            print(f"{provider_id}: CONFIGURED (probe skipped; use --check)")

    if not args.check:
        return 0

    failures = 0
    for item in configured:
        try:
            status = _chat_probe(
                item.api_base, item.api_key, item.model, args.timeout
            )
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
        except Exception as exc:  # noqa: BLE001 - report and continue probing
            print(f"{item.provider_id}: FAIL ({type(exc).__name__})")
            failures += 1
            continue
        healthy = 200 <= status < 300
        print(
            f"{item.provider_id}: {'OK' if healthy else 'FAIL'} "
            f"HTTP {status} model={item.model}"
        )
        if not healthy:
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
