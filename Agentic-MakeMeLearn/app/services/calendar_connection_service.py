"""Service for optional, user-owned external calendar connections.

A user saves their own OAuth client credentials, redirects to the provider and
asks for an explicit sync. Provider credentials and tokens are encrypted at
rest and never serialized by API schemas. Sync is bidirectional: remote changes
are imported, local changes are exported, and unchanged remote deletions cancel
the corresponding local event instead of hard-deleting it.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError, ValidationError
from app.db.enums import (
    CalendarConnectionStatus,
    CalendarProvider,
    CalendarSyncDirection,
    EventKind,
    EventSource,
    EventStatus,
)
from app.observability.audit import AuditEntry
from app.repositories.audit_repository import AuditRepository
from app.repositories.calendar_connection_repository import CalendarConnectionRepository
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendar_connection import (
    CalendarConnectResponse,
    CalendarConnectionRead,
    CalendarCredentialsUpsert,
    CalendarSyncResult,
)
from app.services.calendar_oauth import (
    TokenCipher,
    build_authorization_url,
    create_pkce_challenge,
    delete_remote_event,
    exchange_code,
    fetch_remote_events,
    provider_config,
    push_remote_event,
    refresh_access_token,
)


class CalendarConnectionService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        *,
        settings: Settings | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.settings = settings or get_settings()
        self.connections = CalendarConnectionRepository(session, user_id)
        self.calendar = CalendarRepository(session, user_id)
        self.audit = AuditRepository(session, user_id)
        self.cipher = TokenCipher(self.settings)
        self._http_client = http_client

    async def list_connections(self) -> list[CalendarConnectionRead]:
        rows = await self.connections.list(limit=20)
        return [self._read(row) for row in rows]

    async def upsert_credentials(
        self, payload: CalendarCredentialsUpsert
    ) -> CalendarConnectionRead:
        """Save per-user OAuth client credentials; no environment lookup."""

        connection = await self.connections.get_by_provider(payload.provider)
        created = connection is None
        if connection is None:
            connection = self.connections.new(
                provider=payload.provider,
                status=CalendarConnectionStatus.DISCONNECTED,
                scopes=[],
                sync_direction=payload.sync_direction,
            )
            await self.connections.add(connection)

        client_id = payload.client_id.strip()
        client_secret = payload.client_secret.strip() if payload.client_secret else None
        redirect_uri = payload.redirect_uri.strip() if payload.redirect_uri else None
        tenant = payload.tenant.strip() if payload.tenant else None
        credentials_changed = (
            self.cipher.decrypt(connection.client_id_encrypted) != client_id
            or self.cipher.decrypt(connection.client_secret_encrypted) != client_secret
            or connection.redirect_uri != redirect_uri
            or connection.tenant != tenant
        )
        if credentials_changed and not created:
            # Old access/refresh tokens belong to the previous OAuth client.
            connection.access_token_encrypted = None
            connection.refresh_token_encrypted = None
            connection.token_expires_at = None
            connection.status = CalendarConnectionStatus.DISCONNECTED
            connection.state = None
            connection.code_verifier_encrypted = None

        connection.client_id_encrypted = self.cipher.encrypt(client_id)
        connection.client_secret_encrypted = self.cipher.encrypt(client_secret)
        connection.redirect_uri = redirect_uri
        connection.tenant = tenant
        connection.sync_direction = payload.sync_direction
        connection.last_error = None
        await self.session.flush()
        await self._record("calendar_credentials_saved", connection.id, {"provider": payload.provider.value})
        await self.session.commit()
        return self._read(connection)

    async def connect(
        self, provider: CalendarProvider, *, redirect_uri: str | None = None
    ) -> CalendarConnectResponse:
        connection = await self.connections.get_by_provider(provider)
        if connection is None or not connection.client_id_encrypted:
            raise ValidationError("Save your OAuth client credentials first")
        client_id = self.cipher.decrypt(connection.client_id_encrypted)
        client_secret = self.cipher.decrypt(connection.client_secret_encrypted)
        resolved_redirect = redirect_uri or connection.redirect_uri
        config = provider_config(
            provider,
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=resolved_redirect,
            tenant=connection.tenant,
        )
        state = token_urlsafe(32)
        pkce = create_pkce_challenge()
        connection.status = CalendarConnectionStatus.PENDING
        connection.state = state
        connection.code_verifier_encrypted = self.cipher.encrypt(pkce.verifier)
        connection.scopes = config.scopes
        connection.last_error = None
        await self.session.flush()
        await self._record("calendar_connect_started", connection.id, {"provider": provider.value})
        await self.session.commit()
        return CalendarConnectResponse(
            provider=provider,
            authorization_url=build_authorization_url(
                config,
                state=state,
                redirect_uri=resolved_redirect,
                code_challenge=pkce.challenge,
            ),
            state=state,
        )

    async def complete_oauth(
        self, *, code: str, state: str, redirect_uri: str | None = None
    ) -> CalendarConnectionRead:
        connection = await self.connections.get_by_state(state)
        if connection is None or connection.user_id != self.user_id:
            raise ValidationError("Invalid OAuth state")
        verifier = self.cipher.decrypt(connection.code_verifier_encrypted)
        if not verifier:
            raise ValidationError("OAuth session expired; start again")
        config = provider_config(
            connection.provider,
            client_id=self.cipher.decrypt(connection.client_id_encrypted),
            client_secret=self.cipher.decrypt(connection.client_secret_encrypted),
            redirect_uri=redirect_uri or connection.redirect_uri,
            tenant=connection.tenant,
        )
        async with self._client() as client:
            token = await exchange_code(
                config,
                code=code,
                redirect_uri=redirect_uri or connection.redirect_uri,
                code_verifier=verifier,
                client=client,
            )
        connection.status = CalendarConnectionStatus.CONNECTED
        connection.state = None
        connection.code_verifier_encrypted = None
        connection.access_token_encrypted = self.cipher.encrypt(token.access_token)
        connection.refresh_token_encrypted = self.cipher.encrypt(token.refresh_token)
        connection.token_expires_at = token.expires_at
        connection.scopes = token.scopes or config.scopes
        connection.account_email = token.account_email
        connection.last_error = None
        await self.session.flush()
        await self._record(
            "calendar_connected", connection.id, {"provider": connection.provider.value}
        )
        await self.session.commit()
        return self._read(connection)

    async def disconnect(self, provider: CalendarProvider) -> CalendarConnectionRead:
        connection = await self.connections.get_by_provider(provider)
        if connection is None:
            raise NotFoundError("Calendar connection not found")
        connection.status = CalendarConnectionStatus.DISCONNECTED
        connection.state = None
        connection.code_verifier_encrypted = None
        connection.access_token_encrypted = None
        connection.refresh_token_encrypted = None
        connection.token_expires_at = None
        connection.sync_cursor = None
        connection.last_error = None
        await self.session.flush()
        await self._record("calendar_disconnected", connection.id, {"provider": provider.value})
        await self.session.commit()
        return self._read(connection)

    async def sync(
        self, provider: CalendarProvider, *, start: datetime, end: datetime
    ) -> CalendarSyncResult:
        if end <= start:
            raise ValidationError("end must be after start")
        connection = await self.connections.get_by_provider(provider)
        if connection is None or connection.status != CalendarConnectionStatus.CONNECTED:
            raise NotFoundError("Calendar connection is not connected")

        try:
            access_token = await self._ensure_access_token(connection)
            return await self._sync_events(
                connection, provider, start=start, end=end, access_token=access_token
            )
        except Exception as exc:
            connection.status = CalendarConnectionStatus.ERROR
            connection.last_error = str(exc)[:500]
            await self.session.commit()
            raise

    async def _sync_events(
        self,
        connection: Any,
        provider: CalendarProvider,
        *,
        start: datetime,
        end: datetime,
        access_token: str,
    ) -> CalendarSyncResult:
        imported_created = imported_updated = exported_created = exported_updated = 0
        deleted_remote = cancelled_local = skipped = conflicts = 0
        now = datetime.now(timezone.utc)
        prefix = f"{provider.value}:"
        source = (
            EventSource.GOOGLE
            if provider == CalendarProvider.GOOGLE
            else EventSource.OUTLOOK
        )
        previous_sync = self._utc(connection.last_synced_at)
        latest_remote_change: datetime | None = None

        async with self._client() as client:
            remote_items = await fetch_remote_events(
                provider,
                access_token=access_token,
                start=start,
                end=end,
                client=client,
            )
            remote_by_ext = {
                str(item["external_id"]): item
                for item in remote_items
                if item.get("external_id")
            }

            if connection.sync_direction in (
                CalendarSyncDirection.IMPORT_ONLY,
                CalendarSyncDirection.BIDIRECTIONAL,
            ):
                for external_id, item in remote_by_ext.items():
                    start_at = item.get("start_at")
                    end_at = item.get("end_at")
                    if not isinstance(start_at, datetime) or not isinstance(end_at, datetime):
                        skipped += 1
                        continue
                    remote_updated = self._utc(item.get("updated_at"))
                    if remote_updated is not None:
                        latest_remote_change = max(
                            filter(None, [latest_remote_change, remote_updated])
                        )
                    existing = await self.calendar.get_by_external_id(external_id)
                    if existing is None:
                        await self.calendar.add(
                            self.calendar.new(
                                activity_id=None,
                                title=str(item.get("title") or "External event"),
                                start_at=start_at,
                                end_at=end_at,
                                timezone=str(item.get("timezone") or "UTC"),
                                recurrence_rule=None,
                                kind=EventKind.FLEXIBLE,
                                status=EventStatus.SCHEDULED,
                                source=source,
                                external_id=external_id,
                                last_synced_at=now,
                                updated_at=now,
                            )
                        )
                        imported_created += 1
                        continue

                    event_sync = self._utc(existing.last_synced_at)
                    local_updated = self._utc(existing.updated_at)
                    local_dirty = (
                        event_sync is not None
                        and local_updated is not None
                        and local_updated > event_sync
                    )
                    remote_dirty = remote_updated is None or (
                        previous_sync is None or remote_updated > previous_sync
                    )
                    if local_dirty and remote_dirty:
                        # Both sides changed: keep the user's local edit and let
                        # the export phase push it. Never silently discard it.
                        conflicts += 1
                        continue
                    if remote_dirty:
                        existing.title = str(item.get("title") or existing.title)
                        existing.start_at = start_at
                        existing.end_at = end_at
                        existing.timezone = str(item.get("timezone") or existing.timezone)
                        existing.source = source
                        existing.last_synced_at = now
                        existing.updated_at = now
                        imported_updated += 1

            if connection.sync_direction in (
                CalendarSyncDirection.EXPORT_ONLY,
                CalendarSyncDirection.BIDIRECTIONAL,
            ):
                local_events = await self.calendar.list_between(start, end)
                for event in local_events:
                    if event.kind in (EventKind.FIXED, EventKind.LOCKED):
                        continue
                    local_external_id: str | None = event.external_id
                    if local_external_id and not local_external_id.startswith(prefix):
                        continue

                    if event.status == EventStatus.CANCELLED:
                        if local_external_id:
                            local_remote_id = local_external_id.split(":", 1)[1]
                            await delete_remote_event(
                                provider,
                                access_token=access_token,
                                remote_event_id=local_remote_id,
                                client=client,
                            )
                            deleted_remote += 1
                            event.external_id = None
                            event.last_synced_at = now
                            event.updated_at = now
                        continue

                    remote_item = (
                        remote_by_ext.get(local_external_id) if local_external_id else None
                    )
                    event_sync = (
                        self._utc(event.last_synced_at)
                        or previous_sync
                        or self._utc(event.created_at)
                    )
                    local_updated = self._utc(event.updated_at)
                    local_dirty = local_external_id is None or (
                        event_sync is None
                        or local_updated is None
                        or local_updated > event_sync
                    )
                    if local_external_id and remote_item is None and not local_dirty:
                        # Remote deletion propagates as cancellation, preserving
                        # the local history and allowing later re-scheduling.
                        event.status = EventStatus.CANCELLED
                        event.external_id = None
                        event.last_synced_at = now
                        event.updated_at = now
                        cancelled_local += 1
                        continue
                    if local_external_id and not local_dirty:
                        continue

                    push_remote_id: str | None = (
                        local_external_id.split(":", 1)[1] if local_external_id else None
                    )
                    remote_event_id = await push_remote_event(
                        provider,
                        access_token=access_token,
                        event={
                            "title": event.title,
                            "start_at": event.start_at,
                            "end_at": event.end_at,
                            "timezone": event.timezone,
                        },
                        remote_event_id=push_remote_id,
                        client=client,
                    )
                    new_external_id = f"{provider.value}:{remote_event_id}"
                    if local_external_id is None:
                        exported_created += 1
                    else:
                        exported_updated += 1
                    event.external_id = new_external_id
                    event.last_synced_at = now

        connection.last_synced_at = now
        connection.last_remote_change_at = latest_remote_change
        connection.last_error = None
        await self.session.flush()
        await self._record(
            "calendar_synced",
            connection.id,
            {
                "provider": provider.value,
                "imported_created": imported_created,
                "imported_updated": imported_updated,
                "exported_created": exported_created,
                "exported_updated": exported_updated,
                "deleted_remote": deleted_remote,
                "cancelled_local": cancelled_local,
                "conflicts": conflicts,
            },
        )
        await self.session.commit()
        return CalendarSyncResult(
            provider=provider,
            imported_created=imported_created,
            imported_updated=imported_updated,
            exported_created=exported_created,
            exported_updated=exported_updated,
            deleted_remote=deleted_remote,
            cancelled_local=cancelled_local,
            skipped=skipped,
            conflicts=conflicts,
            last_synced_at=now,
        )

    async def _ensure_access_token(self, connection: Any) -> str:
        access_token = self.cipher.decrypt(connection.access_token_encrypted)
        refresh_token = self.cipher.decrypt(connection.refresh_token_encrypted)
        expires_at = self._utc(connection.token_expires_at)
        now = datetime.now(timezone.utc)
        if access_token and (expires_at is None or expires_at > now + timedelta(seconds=60)):
            return access_token
        if not refresh_token:
            connection.status = CalendarConnectionStatus.ERROR
            connection.last_error = "Missing refresh token; reconnect required"
            await self.session.commit()
            raise ValidationError("Calendar connection needs reconnect")
        config = provider_config(
            connection.provider,
            client_id=self.cipher.decrypt(connection.client_id_encrypted),
            client_secret=self.cipher.decrypt(connection.client_secret_encrypted),
            redirect_uri=connection.redirect_uri,
            tenant=connection.tenant,
        )
        async with self._client() as client:
            token = await refresh_access_token(
                config, refresh_token=refresh_token, client=client
            )
        connection.access_token_encrypted = self.cipher.encrypt(token.access_token)
        connection.refresh_token_encrypted = self.cipher.encrypt(token.refresh_token)
        connection.token_expires_at = token.expires_at
        connection.status = CalendarConnectionStatus.CONNECTED
        connection.last_error = None
        await self.session.commit()
        return token.access_token

    async def _record(self, action: str, resource_id: str, details: dict[str, Any]) -> None:
        await self.audit.flush(
            [
                AuditEntry(
                    user_id=self.user_id,
                    action=action,
                    resource_type="calendar_connection",
                    resource_id=resource_id,
                    details=details,
                    at=datetime.now(timezone.utc),
                )
            ]
        )

    def _client(self) -> httpx.AsyncClient:
        if self._http_client is not None:
            return _NoCloseAsyncClient(self._http_client)  # type: ignore[return-value]
        return httpx.AsyncClient(timeout=20.0)

    @staticmethod
    def _utc(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    def _read(self, row: Any) -> CalendarConnectionRead:
        data = CalendarConnectionRead.model_validate(row).model_dump()
        data["has_client_credentials"] = bool(row.client_id_encrypted)
        return CalendarConnectionRead.model_validate(data)


class _NoCloseAsyncClient:
    """Reuse an injected client without closing it."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def __aenter__(self) -> httpx.AsyncClient:
        return self._client

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None
