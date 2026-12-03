from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.core.config import Settings
from app.db.enums import (
    CalendarConnectionStatus,
    CalendarProvider,
    CalendarSyncDirection,
    EventKind,
    EventSource,
    EventStatus,
)
from app.schemas.calendar_connection import CalendarCredentialsUpsert
from app.services.calendar_connection_service import CalendarConnectionService


def _google_event(
    event_id: str,
    title: str,
    day: int,
    *,
    updated: str = "2026-05-10T09:00:00Z",
) -> dict[str, Any]:
    return {
        "id": event_id,
        "summary": title,
        "start": {"dateTime": f"2026-05-{day:02d}T10:00:00Z", "timeZone": "UTC"},
        "end": {"dateTime": f"2026-05-{day:02d}T11:00:00Z", "timeZone": "UTC"},
        "updated": updated,
    }


def _outlook_event(event_id: str, title: str, day: int) -> dict[str, Any]:
    return {
        "id": event_id,
        "subject": title,
        "start": {"dateTime": f"2026-05-{day:02d}T10:00:00", "timeZone": "UTC"},
        "end": {"dateTime": f"2026-05-{day:02d}T11:00:00", "timeZone": "UTC"},
        "lastModifiedDateTime": "2026-05-11T09:00:00Z",
    }


def _mock_transport(state: dict[str, Any]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        path = request.url.path
        method = request.method

        if method == "POST" and path.endswith("/token"):
            body = request.content.decode("utf-8")
            if "code_verifier=" not in body:
                return httpx.Response(400, json={"error": "missing_pkce"})
            provider = "google" if path == "/token" else "outlook"
            return httpx.Response(
                200,
                json={
                    "access_token": f"{provider}-access",
                    "refresh_token": f"{provider}-refresh",
                    "expires_in": 3600,
                    "scope": "offline_access calendar.events",
                },
            )

        if path == "/calendar/v3/calendars/primary/events":
            if method == "GET":
                return httpx.Response(200, json={"items": state["google"]})
            if method == "POST":
                payload = json.loads(request.content)
                item = _google_event(
                    f"created-{len(state['google']) + 1}",
                    payload["summary"],
                    11,
                    updated=datetime.now(timezone.utc).isoformat(),
                )
                item["start"]["dateTime"] = payload["start"]["dateTime"]
                item["end"]["dateTime"] = payload["end"]["dateTime"]
                state["google"].append(item)
                return httpx.Response(200, json={"id": item["id"]})

        if path.startswith("/calendar/v3/calendars/primary/events/"):
            event_id = path.rsplit("/", 1)[1]
            index = next(
                (i for i, item in enumerate(state["google"]) if item["id"] == event_id),
                None,
            )
            if method == "PATCH" and index is not None:
                payload = json.loads(request.content)
                state["google"][index]["summary"] = payload["summary"]
                state["google"][index]["updated"] = datetime.now(timezone.utc).isoformat()
                return httpx.Response(200, json={"id": event_id})
            if method == "DELETE" and index is not None:
                state["google"].pop(index)
                return httpx.Response(204)
            return httpx.Response(404, json={"error": "not_found"})

        if path == "/v1.0/me/calendarView" and method == "GET":
            return httpx.Response(200, json={"value": state["outlook"]})

        if path == "/v1.0/me/events" and method == "POST":
            payload = json.loads(request.content)
            item = _outlook_event(f"outlook-created-{len(state['outlook']) + 1}", payload["subject"], 11)
            state["outlook"].append(item)
            return httpx.Response(201, json={"id": item["id"]})

        if path.startswith("/v1.0/me/events/"):
            event_id = path.rsplit("/", 1)[1]
            index = next(
                (i for i, item in enumerate(state["outlook"]) if item["id"] == event_id),
                None,
            )
            if method == "PATCH" and index is not None:
                payload = json.loads(request.content)
                state["outlook"][index]["subject"] = payload["subject"]
                return httpx.Response(200, json={"id": event_id})
            if method == "DELETE" and index is not None:
                state["outlook"].pop(index)
                return httpx.Response(204)
            return httpx.Response(404, json={"error": "not_found"})

        return httpx.Response(404, json={"error": "not mocked", "path": path})

    return httpx.MockTransport(handler)


def _fresh_state() -> dict[str, Any]:
    return {
        "google": [_google_event("evt1", "Google Meeting", 10)],
        "outlook": [_outlook_event("out1", "Outlook Meeting", 11)],
        "requests": [],
    }


def _clear_provider_env(monkeypatch: Any) -> None:
    for name in (
        "GOOGLE_CALENDAR_CLIENT_ID",
        "GOOGLE_CALENDAR_CLIENT_SECRET",
        "GOOGLE_CALENDAR_REDIRECT_URI",
        "OUTLOOK_CALENDAR_CLIENT_ID",
        "OUTLOOK_CALENDAR_CLIENT_SECRET",
        "OUTLOOK_CALENDAR_REDIRECT_URI",
    ):
        monkeypatch.delenv(name, raising=False)


async def test_credentials_are_user_owned_encrypted_and_pkce(session, user, settings: Settings, monkeypatch):
    _clear_provider_env(monkeypatch)
    state = _fresh_state()
    client = httpx.AsyncClient(transport=_mock_transport(state))
    service = CalendarConnectionService(
        session, user.id, settings=settings, http_client=client
    )

    read = await service.upsert_credentials(
        CalendarCredentialsUpsert(
            provider=CalendarProvider.GOOGLE,
            client_id="user-owned-client",
            client_secret=None,
            redirect_uri="http://localhost/callback",
        )
    )
    # Public OAuth client: secret is optional and credentials come from the user.
    assert read.has_client_credentials is True
    assert "client_id_encrypted" not in read.model_dump()
    assert "client_secret" not in read.model_dump()

    db_conn = await service.connections.get_by_provider(CalendarProvider.GOOGLE)
    assert db_conn is not None
    assert db_conn.client_id_encrypted != "user-owned-client"

    connect = await service.connect(CalendarProvider.GOOGLE)
    assert "client_id=user-owned-client" in connect.authorization_url
    assert "code_challenge=" in connect.authorization_url
    assert "code_challenge_method=S256" in connect.authorization_url
    db_conn = await service.connections.get_by_provider(CalendarProvider.GOOGLE)
    assert db_conn is not None
    assert db_conn.code_verifier_encrypted is not None

    connected = await service.complete_oauth(
        code="code123", state=connect.state, redirect_uri="http://localhost/callback"
    )
    assert connected.status == CalendarConnectionStatus.CONNECTED
    assert "access_token_encrypted" not in connected.model_dump()
    db_conn = await service.connections.get_by_provider(CalendarProvider.GOOGLE)
    assert db_conn is not None
    assert db_conn.access_token_encrypted != "google-access"
    assert db_conn.refresh_token_encrypted != "google-refresh"
    assert db_conn.code_verifier_encrypted is None
    assert any(b"code_verifier=" in req.content for req in state["requests"])
    await client.aclose()


async def test_google_bidirectional_sync(session, user, settings: Settings, monkeypatch):
    _clear_provider_env(monkeypatch)
    state = _fresh_state()
    client = httpx.AsyncClient(transport=_mock_transport(state))
    service = CalendarConnectionService(
        session, user.id, settings=settings, http_client=client
    )
    await service.upsert_credentials(
        CalendarCredentialsUpsert(
            provider=CalendarProvider.GOOGLE,
            client_id="gid",
            client_secret="gsecret",
            redirect_uri="http://localhost/callback",
            sync_direction=CalendarSyncDirection.BIDIRECTIONAL,
        )
    )
    connect = await service.connect(CalendarProvider.GOOGLE)
    await service.complete_oauth(
        code="code", state=connect.state, redirect_uri="http://localhost/callback"
    )

    start = datetime(2026, 5, 10, tzinfo=timezone.utc)
    end = datetime(2026, 5, 12, tzinfo=timezone.utc)

    first = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert first.imported_created == 1
    assert first.exported_created == 0
    events = await service.calendar.list_between(start, end)
    assert len(events) == 1
    assert events[0].source == EventSource.GOOGLE
    assert events[0].external_id == "google:evt1"

    second = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert second.imported_created == 0
    assert second.imported_updated == 0
    assert second.exported_created == 0
    assert second.exported_updated == 0

    # Local edit is pushed to the provider.
    events = await service.calendar.list_between(start, end)
    events[0].title = "Renamed locally"
    events[0].updated_at = datetime.now(timezone.utc) + timedelta(seconds=5)
    third = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert third.exported_updated == 1
    assert state["google"][0]["summary"] == "Renamed locally"

    # New local event is pushed to the provider.
    await service.calendar.add(
        service.calendar.new(
            activity_id=None,
            title="Local class",
            start_at=datetime(2026, 5, 11, 12, tzinfo=timezone.utc),
            end_at=datetime(2026, 5, 11, 13, tzinfo=timezone.utc),
            timezone="UTC",
            recurrence_rule=None,
            kind=EventKind.FLEXIBLE,
            status=EventStatus.SCHEDULED,
            source=EventSource.AGENT,
        )
    )
    fourth = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert fourth.exported_created == 1
    assert any(item["summary"] == "Local class" for item in state["google"])

    # Remote deletion cancels the local event instead of hard-deleting it.
    state["google"] = [item for item in state["google"] if item["id"] != "evt1"]
    fifth = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert fifth.cancelled_local == 1
    events_after_delete = await service.calendar.list_between(start, end)
    cancelled = next(item for item in events_after_delete if item.title == "Renamed locally")
    assert cancelled.status == EventStatus.CANCELLED
    assert cancelled.external_id is None

    # Local cancellation removes the remote event.
    linked = await service.calendar.get_by_external_id("google:created-2")
    assert linked is not None
    linked.status = EventStatus.CANCELLED
    linked.updated_at = datetime.now(timezone.utc) + timedelta(seconds=5)
    sixth = await service.sync(CalendarProvider.GOOGLE, start=start, end=end)
    assert sixth.deleted_remote == 1
    assert all(item["id"] != "created-2" for item in state["google"])
    await client.aclose()


async def test_outlook_import_with_user_credentials(session, user, settings: Settings, monkeypatch):
    _clear_provider_env(monkeypatch)
    state = _fresh_state()
    client = httpx.AsyncClient(transport=_mock_transport(state))
    service = CalendarConnectionService(
        session, user.id, settings=settings, http_client=client
    )
    await service.upsert_credentials(
        CalendarCredentialsUpsert(
            provider=CalendarProvider.OUTLOOK,
            client_id="mid",
            redirect_uri="http://localhost/callback",
            tenant="common",
            sync_direction=CalendarSyncDirection.IMPORT_ONLY,
        )
    )
    connect = await service.connect(CalendarProvider.OUTLOOK)
    assert "login.microsoftonline.com" in connect.authorization_url
    await service.complete_oauth(code="code", state=connect.state)
    result = await service.sync(
        CalendarProvider.OUTLOOK,
        start=datetime(2026, 5, 11, tzinfo=timezone.utc),
        end=datetime(2026, 5, 12, tzinfo=timezone.utc),
    )
    assert result.imported_created == 1
    assert result.exported_created == 0
    events = await service.calendar.list_between(
        datetime(2026, 5, 11, tzinfo=timezone.utc),
        datetime(2026, 5, 12, tzinfo=timezone.utc),
    )
    assert events[0].source == EventSource.OUTLOOK
    assert events[0].external_id == "outlook:out1"
    await client.aclose()
