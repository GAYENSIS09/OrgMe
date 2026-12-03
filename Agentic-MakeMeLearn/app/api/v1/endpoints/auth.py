"""Authentication endpoints for the mobile OIDC/PKCE flow.

The mobile client performs the browser leg and posts the authorization code
here. The API exchanges and validates it, maps the external identity to a local
user, and returns a regular bearer token for the rest of the API.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, get_current_user_id
from app.db.models.user import User
from app.db.session import get_db_session
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthConfigResponse,
    DevLoginRequest,
    OidcExchangeRequest,
    TokenResponse,
)
from app.schemas.profile import UserRead
from app.services.oidc_service import OIDCService
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_oidc_service(settings: Settings = Depends(get_settings)) -> OIDCService:
    return OIDCService(settings)


def get_auth_service(session: AsyncSession = Depends(get_db_session)) -> UserService:
    return UserService(session, UserRepository(session))


def _token_response(user: User, settings: Settings) -> TokenResponse:
    ttl = settings.access_token_ttl_seconds
    return TokenResponse(
        access_token=create_access_token(
            user.id, email=user.email, expires_in_seconds=ttl
        ),
        expires_in=ttl,
        user=UserRead.model_validate(user),
    )


@router.get("/config", response_model=AuthConfigResponse)
async def auth_config(
    settings: Settings = Depends(get_settings),
    oidc: OIDCService = Depends(get_oidc_service),
) -> AuthConfigResponse:
    """Publish the non-secret settings the mobile client needs."""

    if not settings.oidc_configured:
        return AuthConfigResponse(enabled=False, dev_login_enabled=settings.dev_login_enabled)

    return AuthConfigResponse(
        enabled=True,
        issuer=settings.oidc_issuer,
        client_id=settings.oidc_client_id,
        redirect_uri=settings.oidc_redirect_uri,
        authorization_endpoint=await oidc.authorization_endpoint(),
        scopes=settings.oidc_scope_list,
        dev_login_enabled=settings.dev_login_enabled,
    )


@router.post("/oidc/exchange", response_model=TokenResponse)
async def oidc_exchange(
    payload: OidcExchangeRequest,
    settings: Settings = Depends(get_settings),
    oidc: OIDCService = Depends(get_oidc_service),
    users: UserService = Depends(get_auth_service),
) -> TokenResponse:
    """Exchange an authorization code for a local bearer token."""

    if not settings.oidc_configured:
        raise AuthenticationError("OIDC login is not configured")

    identity = await oidc.exchange_code(
        code=payload.code,
        code_verifier=payload.code_verifier,
        redirect_uri=payload.redirect_uri,
        nonce=payload.nonce,
    )
    user = await users.ensure_identity_user(
        subject=identity.subject,
        email=identity.email,
        full_name=identity.name,
    )
    return _token_response(user, settings)


@router.post("/dev-login", response_model=TokenResponse)
async def dev_login(
    payload: DevLoginRequest,
    settings: Settings = Depends(get_settings),
    users: UserService = Depends(get_auth_service),
) -> TokenResponse:
    """Development-only login. Disabled in production regardless of env vars."""

    if not settings.dev_login_enabled:
        raise AuthenticationError("The development login is disabled")
    user = await users.ensure_email_user(
        email=payload.email, full_name=payload.full_name
    )
    return _token_response(user, settings)


@router.get("/me", response_model=UserRead)
async def current_user(
    user_id: str = Depends(get_current_user_id),
    users: UserService = Depends(get_auth_service),
) -> UserRead:
    user = await users.get(user_id)
    return UserRead.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout() -> None:
    """Bearer tokens are stateless; the client discards its copy."""

    return None
