"""Bearer JWT authentication helpers.

Authentication always requires a signed bearer token. There is no header-based
identity shortcut: supplying an ``X-User-Id`` header never authenticates a
request. Tokens are issued by the OIDC exchange (or the development login) in
``app.api.v1.endpoints.auth``; no agent code is involved.
"""

from __future__ import annotations

import time
from typing import Annotated

import jwt
from fastapi import Header

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError

_ALGORITHM = "HS256"
_DEV_SIGNING_KEY = "make-me-learn-development-signing-key-not-for-production"


def _signing_key() -> str:
    """Return the signing key, with a deterministic development fallback.

    Production configuration refuses to start without an injected secret (see
    ``Settings._validate_production_configuration``), so the fallback can only
    ever be used by development and test processes.
    """

    settings = get_settings()
    secret = settings.secret_key.strip()
    if secret:
        return secret
    return _DEV_SIGNING_KEY


def create_access_token(
    user_id: str,
    *,
    email: str | None = None,
    expires_in_seconds: int | None = None,
) -> str:
    settings = get_settings()
    now = int(time.time())
    ttl = expires_in_seconds or settings.access_token_ttl_seconds
    payload: dict[str, object] = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + ttl,
        "iss": settings.app_name,
    }
    if email:
        payload["email"] = email
    return jwt.encode(payload, _signing_key(), algorithm=_ALGORITHM)


def decode_access_token(token: str) -> str:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            _signing_key(),
            algorithms=[_ALGORITHM],
            issuer=settings.app_name,
            options={"require": ["sub", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired access token") from exc

    subject = payload.get("sub")
    if not subject:
        raise AuthenticationError("Access token has no subject")
    return str(subject)


async def get_current_user_id(
    authorization: Annotated[str | None, Header()] = None,
) -> str:
    """FastAPI dependency returning the authenticated user identifier.

    Only ``Authorization: Bearer <JWT>`` is accepted, in every environment.
    """

    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("Missing bearer token")

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AuthenticationError("Missing bearer token")
    return decode_access_token(token)
