"""OAuth and bidirectional sync helpers for external calendar providers.

All provider calls are isolated here so tests can inject a fake HTTP client.
OAuth client credentials, redirect URI and tenant are supplied by each user and
stored encrypted in the database; they are never read from ``.env``.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings, get_settings
from app.core.exceptions import ValidationError
from app.db.enums import CalendarProvider


@dataclass(frozen=True)
class OAuthConfig:
    provider: CalendarProvider
    client_id: str
    client_secret: str | None
    auth_url: str
    token_url: str
    scopes: list[str]
    redirect_uri: str | None


@dataclass
class OAuthToken:
    access_token: str
    refresh_token: str | None
    expires_at: datetime | None
    scopes: list[str]
    account_email: str | None = None


@dataclass(frozen=True)
class PKCEChallenge:
    verifier: str
    challenge: str


class TokenCipher:
    """Encrypt user-supplied OAuth secrets at rest with Fernet.

    The key is derived from the deployment application secret. It is not a
    provider credential and is never stored in the database or returned by the
    API.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        cfg = settings or get_settings()
        secret = (cfg.calendar_oauth_token_secret or cfg.secret_key or "dev-secret").strip()
        digest = hashlib.sha256(secret.encode("utf-8")).digest()
        self._fernet = Fernet(base64.urlsafe_b64encode(digest))

    def encrypt(self, value: str | None) -> str | None:
        if not value:
            return None
        return self._fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def decrypt(self, value: str | None) -> str | None:
        if not value:
            return None
        try:
            return self._fernet.decrypt(value.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValidationError("Stored calendar token cannot be decrypted") from exc


def create_pkce_challenge() -> PKCEChallenge:
    """Create a S256 PKCE challenge for public or confidential OAuth clients."""

    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return PKCEChallenge(verifier=verifier, challenge=challenge)


def provider_config(
    provider: CalendarProvider,
    *,
    client_id: str | None,
    client_secret: str | None = None,
    redirect_uri: str | None,
    tenant: str | None = None,
) -> OAuthConfig:
    """Build provider endpoints from user-owned credentials.

    ``client_secret`` is optional so public clients can use PKCE without
    embedding a shared secret in application configuration.
    """

    if not client_id:
        raise ValidationError(
            f"{provider.value} OAuth client id is missing; save your credentials first"
        )
    secret = client_secret.strip() if isinstance(client_secret, str) else None
    if provider == CalendarProvider.GOOGLE:
        return OAuthConfig(
            provider=provider,
            client_id=client_id.strip(),
            client_secret=secret or None,
            auth_url="https://accounts.google.com/o/oauth2/v2/auth",
            token_url="https://oauth2.googleapis.com/token",
            scopes=[
                "openid",
                "email",
                "https://www.googleapis.com/auth/calendar.events",
            ],
            redirect_uri=redirect_uri,
        )

    tenant_name = (tenant or "common").strip() or "common"
    return OAuthConfig(
        provider=provider,
        client_id=client_id.strip(),
        client_secret=secret or None,
        auth_url=f"https://login.microsoftonline.com/{tenant_name}/oauth2/v2.0/authorize",
        token_url=f"https://login.microsoftonline.com/{tenant_name}/oauth2/v2.0/token",
        scopes=["offline_access", "User.Read", "Calendars.ReadWrite"],
        redirect_uri=redirect_uri,
    )


def build_authorization_url(
    config: OAuthConfig,
    *,
    state: str,
    redirect_uri: str | None,
    code_challenge: str,
) -> str:
    resolved_redirect = redirect_uri or config.redirect_uri
    if not resolved_redirect:
        raise ValidationError("redirect_uri is required for calendar OAuth")
    query = {
        "client_id": config.client_id,
        "response_type": "code",
        "redirect_uri": resolved_redirect,
        "scope": " ".join(config.scopes),
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if config.provider == CalendarProvider.GOOGLE:
        query.update(
            {
                "access_type": "offline",
                "prompt": "consent",
                "include_granted_scopes": "true",
            }
        )
    else:
        query["response_mode"] = "query"
    return f"{config.auth_url}?{urlencode(query)}"


async def exchange_code(
    config: OAuthConfig,
    *,
    code: str,
    redirect_uri: str | None,
    code_verifier: str,
    client: httpx.AsyncClient,
) -> OAuthToken:
    resolved_redirect = redirect_uri or config.redirect_uri
    if not resolved_redirect:
        raise ValidationError("redirect_uri is required for calendar OAuth")
    data = {
        "client_id": config.client_id,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": resolved_redirect,
        "code_verifier": code_verifier,
    }
    if config.client_secret:
        data["client_secret"] = config.client_secret
    response = await client.post(config.token_url, data=data)
    response.raise_for_status()
    return _token_from_payload(response.json())


async def refresh_access_token(
    config: OAuthConfig, *, refresh_token: str, client: httpx.AsyncClient
) -> OAuthToken:
    data = {
        "client_id": config.client_id,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }
    if config.client_secret:
        data["client_secret"] = config.client_secret
    response = await client.post(config.token_url, data=data)
    response.raise_for_status()
    payload = response.json()
    token = _token_from_payload(payload)
    if not token.refresh_token:
        token.refresh_token = refresh_token
    return token


async def fetch_remote_events(
    provider: CalendarProvider,
    *,
    access_token: str,
    start: datetime,
    end: datetime,
    client: httpx.AsyncClient,
) -> list[dict[str, Any]]:
    if provider == CalendarProvider.GOOGLE:
        params = {
            "timeMin": start.astimezone(timezone.utc).isoformat(),
            "timeMax": end.astimezone(timezone.utc).isoformat(),
            "singleEvents": "true",
            "orderBy": "startTime",
        }
        response = await client.get(
            "https://www.googleapis.com/calendar/v3/calendars/primary/events",
            params=params,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return [
            item
            for raw in response.json().get("items", [])
            if (item := _normalize_google_event(raw)) is not None
        ]

    params = {
        "startDateTime": start.astimezone(timezone.utc).isoformat(),
        "endDateTime": end.astimezone(timezone.utc).isoformat(),
        "$orderby": "start/dateTime",
        "$top": "100",
    }
    response = await client.get(
        "https://graph.microsoft.com/v1.0/me/calendarView",
        params=params,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    response.raise_for_status()
    return [
        item
        for raw in response.json().get("value", [])
        if (item := _normalize_outlook_event(raw)) is not None
    ]


async def push_remote_event(
    provider: CalendarProvider,
    *,
    access_token: str,
    event: dict[str, Any],
    remote_event_id: str | None,
    client: httpx.AsyncClient,
) -> str:
    """Create or update a remote event. Returns the provider event id."""

    headers = {"Authorization": f"Bearer {access_token}"}
    if provider == CalendarProvider.GOOGLE:
        body = {
            "summary": event["title"],
            "start": {
                "dateTime": event["start_at"].isoformat(),
                "timeZone": event.get("timezone", "UTC"),
            },
            "end": {
                "dateTime": event["end_at"].isoformat(),
                "timeZone": event.get("timezone", "UTC"),
            },
        }
        if remote_event_id:
            response = await client.patch(
                f"https://www.googleapis.com/calendar/v3/calendars/primary/events/{remote_event_id}",
                json=body,
                headers=headers,
            )
        else:
            response = await client.post(
                "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                json=body,
                headers=headers,
            )
        response.raise_for_status()
        return str(response.json()["id"])

    body = {
        "subject": event["title"],
        "start": {
            "dateTime": event["start_at"].replace(tzinfo=None).isoformat(),
            "timeZone": event.get("timezone", "UTC"),
        },
        "end": {
            "dateTime": event["end_at"].replace(tzinfo=None).isoformat(),
            "timeZone": event.get("timezone", "UTC"),
        },
    }
    if remote_event_id:
        response = await client.patch(
            f"https://graph.microsoft.com/v1.0/me/events/{remote_event_id}",
            json=body,
            headers=headers,
        )
    else:
        response = await client.post(
            "https://graph.microsoft.com/v1.0/me/events",
            json=body,
            headers=headers,
        )
    response.raise_for_status()
    return str(response.json()["id"])


async def delete_remote_event(
    provider: CalendarProvider,
    *,
    access_token: str,
    remote_event_id: str,
    client: httpx.AsyncClient,
) -> None:
    headers = {"Authorization": f"Bearer {access_token}"}
    if provider == CalendarProvider.GOOGLE:
        response = await client.delete(
            f"https://www.googleapis.com/calendar/v3/calendars/primary/events/{remote_event_id}",
            headers=headers,
        )
    else:
        response = await client.delete(
            f"https://graph.microsoft.com/v1.0/me/events/{remote_event_id}",
            headers=headers,
        )
    if response.status_code not in (200, 204, 404):
        response.raise_for_status()


def _token_from_payload(payload: dict[str, Any]) -> OAuthToken:
    access_token = str(payload.get("access_token") or "").strip()
    if not access_token:
        raise ValidationError("OAuth provider did not return an access token")
    refresh = payload.get("refresh_token")
    expires_in = payload.get("expires_in")
    expires_at = None
    if isinstance(expires_in, (int, float)):
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))
    scope = payload.get("scope")
    scopes = scope.split() if isinstance(scope, str) and scope.strip() else []
    email = payload.get("email")
    return OAuthToken(
        access_token=access_token,
        refresh_token=str(refresh) if refresh else None,
        expires_at=expires_at,
        scopes=scopes,
        account_email=str(email) if email else None,
    )


def _parse_remote_dt(value: str | None, tz: str | None = None) -> datetime | None:
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_google_event(raw: dict[str, Any]) -> dict[str, Any] | None:
    start_obj = raw.get("start") or {}
    end_obj = raw.get("end") or {}
    start = _parse_remote_dt(
        start_obj.get("dateTime") or start_obj.get("date"), start_obj.get("timeZone")
    )
    end = _parse_remote_dt(
        end_obj.get("dateTime") or end_obj.get("date"), end_obj.get("timeZone")
    )
    event_id = raw.get("id")
    if not event_id or start is None or end is None or end <= start:
        return None
    return {
        "external_id": f"google:{event_id}",
        "remote_id": str(event_id),
        "title": str(raw.get("summary") or "Google event"),
        "start_at": start,
        "end_at": end,
        "timezone": str(start_obj.get("timeZone") or "UTC"),
        "updated_at": _parse_remote_dt(raw.get("updated")),
    }


def _normalize_outlook_event(raw: dict[str, Any]) -> dict[str, Any] | None:
    start_obj = raw.get("start") or {}
    end_obj = raw.get("end") or {}
    start = _parse_remote_dt(start_obj.get("dateTime"), start_obj.get("timeZone"))
    end = _parse_remote_dt(end_obj.get("dateTime"), end_obj.get("timeZone"))
    event_id = raw.get("id")
    if not event_id or start is None or end is None or end <= start:
        return None
    subject = raw.get("subject")
    return {
        "external_id": f"outlook:{event_id}",
        "remote_id": str(event_id),
        "title": str(subject or "Outlook event"),
        "start_at": start,
        "end_at": end,
        "timezone": str(start_obj.get("timeZone") or "UTC"),
        "updated_at": _parse_remote_dt(raw.get("lastModifiedDateTime")),
    }
