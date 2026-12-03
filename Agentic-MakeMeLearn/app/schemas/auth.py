"""Authentication contracts for the mobile OIDC/PKCE flow."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.profile import UserRead


class AuthConfigResponse(BaseModel):
    """Public discovery data the mobile app needs to build a PKCE request."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    issuer: str | None = None
    client_id: str | None = None
    redirect_uri: str | None = None
    authorization_endpoint: str | None = None
    scopes: list[str] = Field(default_factory=list)
    dev_login_enabled: bool = False


class OidcExchangeRequest(BaseModel):
    """Authorization code returned by the provider plus its PKCE verifier."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=4096)
    code_verifier: str = Field(min_length=43, max_length=128)
    redirect_uri: str | None = Field(default=None, max_length=2000)
    state: str | None = Field(default=None, max_length=512)
    nonce: str | None = Field(default=None, max_length=512)


class DevLoginRequest(BaseModel):
    """Development-only passwordless identity selection."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    full_name: str | None = Field(default=None, max_length=200)


class TokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead


__all__ = [
    "AuthConfigResponse",
    "DevLoginRequest",
    "OidcExchangeRequest",
    "TokenResponse",
]
