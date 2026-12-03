"""OpenID Connect relying-party helpers for the mobile app.

The Android client performs the browser leg (Authorization Code + PKCE) and
posts the authorization code back to the API. This service exchanges the code
at the provider's token endpoint, validates the returned ID token against the
provider's published JWKS, and returns a small verified identity. The API then
maps that identity to a local user and issues its own bearer token.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError

_ALLOWED_ALGORITHMS = frozenset(
    {"RS256", "RS384", "RS512", "ES256", "ES384", "ES512", "PS256", "PS384", "PS512"}
)
_DISCOVERY_TTL_SECONDS = 3600
_JWKS_TTL_SECONDS = 300


@dataclass(frozen=True)
class OIDCIdentity:
    """Verified claims needed to find or create a local user."""

    subject: str
    email: str
    name: str | None = None


class OIDCService:
    """Discovery, PKCE authorization and ID-token verification."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._client = client
        self._discovery: dict[str, Any] | None = None
        self._discovery_at = 0.0
        self._jwks: dict[str, Any] | None = None
        self._jwks_at = 0.0

    # ------------------------------------------------------------------
    # Provider metadata
    # ------------------------------------------------------------------
    @property
    def issuer(self) -> str:
        return (self.settings.oidc_issuer or "").strip().rstrip("/")

    async def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        if self._client is not None:
            return await self._client.request(method, url, **kwargs)
        async with httpx.AsyncClient(timeout=10.0) as client:
            return await client.request(method, url, **kwargs)

    async def discovery(self, *, refresh: bool = False) -> dict[str, Any]:
        """Return the provider's OpenID configuration document."""

        now = time.monotonic()
        if (
            not refresh
            and self._discovery is not None
            and now - self._discovery_at < _DISCOVERY_TTL_SECONDS
        ):
            return self._discovery

        if not self.issuer:
            raise AuthenticationError("OIDC issuer is not configured")
        try:
            response = await self._request(
                "GET", f"{self.issuer}/.well-known/openid-configuration"
            )
            response.raise_for_status()
            document = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AuthenticationError(
                "The identity provider metadata could not be loaded"
            ) from exc

        advertised = str(document.get("issuer") or "").rstrip("/")
        if advertised and advertised != self.issuer:
            raise AuthenticationError("The identity provider issuer does not match")
        if not document.get("authorization_endpoint") or not document.get(
            "token_endpoint"
        ):
            raise AuthenticationError("The identity provider metadata is incomplete")

        self._discovery = document
        self._discovery_at = now
        return document

    async def authorization_endpoint(self) -> str | None:
        try:
            document = await self.discovery()
        except AuthenticationError:
            return None
        return str(document.get("authorization_endpoint") or "") or None

    def build_authorization_url(
        self,
        *,
        endpoint: str,
        state: str,
        code_challenge: str,
        nonce: str | None = None,
    ) -> str:
        """Build an S256 PKCE authorization URL for the mobile client."""

        if not self.settings.oidc_client_id:
            raise AuthenticationError("OIDC client id is not configured")
        scopes = self.settings.oidc_scope_list
        if "openid" not in scopes:
            scopes = ["openid", *scopes]
        query = {
            "client_id": self.settings.oidc_client_id,
            "response_type": "code",
            "redirect_uri": self.settings.oidc_redirect_uri,
            "scope": " ".join(scopes),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        if nonce:
            query["nonce"] = nonce
        separator = "&" if "?" in endpoint else "?"
        return f"{endpoint}{separator}{urlencode(query)}"

    # ------------------------------------------------------------------
    # Code exchange and token validation
    # ------------------------------------------------------------------
    async def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str | None = None,
        nonce: str | None = None,
    ) -> OIDCIdentity:
        if not self.settings.oidc_configured:
            raise AuthenticationError("OIDC login is not configured")

        document = await self.discovery()
        token_endpoint = str(document["token_endpoint"])
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri or self.settings.oidc_redirect_uri,
            "client_id": self.settings.oidc_client_id,
            "code_verifier": code_verifier,
        }
        secret = (self.settings.oidc_client_secret or "").strip()
        if secret:
            data["client_secret"] = secret

        try:
            response = await self._request(
                "POST",
                token_endpoint,
                data=data,
                headers={"Accept": "application/json"},
            )
        except httpx.HTTPError as exc:
            raise AuthenticationError(
                "The identity provider could not be reached"
            ) from exc

        if response.status_code >= 400:
            raise AuthenticationError("The authorization code was rejected")
        try:
            payload = response.json()
        except ValueError as exc:
            raise AuthenticationError(
                "The identity provider returned an invalid response"
            ) from exc

        id_token = payload.get("id_token")
        if not isinstance(id_token, str) or not id_token.strip():
            raise AuthenticationError("The identity provider returned no ID token")

        claims = await self._verify_id_token(id_token, nonce=nonce)
        return self._identity_from_claims(claims)

    async def _verify_id_token(
        self, token: str, *, nonce: str | None = None
    ) -> dict[str, Any]:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise AuthenticationError("The ID token is malformed") from exc

        algorithm = str(header.get("alg") or "")
        if algorithm not in _ALLOWED_ALGORITHMS:
            raise AuthenticationError("The ID token uses an unsupported algorithm")

        key = await self._signing_key(header.get("kid"), algorithm)
        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=self.settings.oidc_client_id,
                issuer=self.issuer,
                options={"require": ["sub", "exp", "iat"]},
            )
        except jwt.PyJWTError as exc:
            raise AuthenticationError("The ID token is not valid") from exc

        if nonce and claims.get("nonce") != nonce:
            raise AuthenticationError("The ID token nonce does not match")

        authorized_party = claims.get("azp")
        if authorized_party and authorized_party != self.settings.oidc_client_id:
            raise AuthenticationError("The ID token was issued to another client")

        return claims

    async def _signing_key(self, kid: str | None, algorithm: str) -> Any:
        jwks = await self._jwks_document()
        key = _select_jwk(jwks, kid)
        if key is None:
            jwks = await self._jwks_document(refresh=True)
            key = _select_jwk(jwks, kid)
        if key is None:
            raise AuthenticationError("The ID token signing key is unknown")
        try:
            return jwt.PyJWK(key, algorithm=algorithm).key
        except jwt.PyJWTError as exc:
            raise AuthenticationError("The ID token signing key is invalid") from exc

    async def _jwks_document(self, *, refresh: bool = False) -> dict[str, Any]:
        now = time.monotonic()
        if (
            not refresh
            and self._jwks is not None
            and now - self._jwks_at < _JWKS_TTL_SECONDS
        ):
            return self._jwks

        document = await self.discovery()
        uri = document.get("jwks_uri")
        if not isinstance(uri, str) or not uri:
            raise AuthenticationError("The identity provider publishes no signing keys")
        try:
            response = await self._request("GET", uri)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AuthenticationError(
                "The identity provider signing keys could not be loaded"
            ) from exc
        if not isinstance(payload.get("keys"), list):
            raise AuthenticationError("The identity provider signing keys are invalid")

        self._jwks = payload
        self._jwks_at = now
        return payload

    @staticmethod
    def _identity_from_claims(claims: dict[str, Any]) -> OIDCIdentity:
        subject = str(claims.get("sub") or "").strip()
        if not subject:
            raise AuthenticationError("The ID token has no subject")

        raw_email = claims.get("email") or claims.get("preferred_username")
        email = str(raw_email or "").strip().lower()
        if not email or "@" not in email:
            raise AuthenticationError(
                "The identity provider did not share a verified email address"
            )
        if claims.get("email_verified") is False:
            raise AuthenticationError("The email address is not verified")

        raw_name = claims.get("name") or claims.get("given_name")
        name = str(raw_name).strip() if raw_name else None
        return OIDCIdentity(subject=subject, email=email, name=name or None)


def _select_jwk(jwks: dict[str, Any], kid: str | None) -> dict[str, Any] | None:
    keys = [key for key in jwks.get("keys", []) if isinstance(key, dict)]
    if kid:
        for key in keys:
            if key.get("kid") == kid:
                return key
        return None
    signing = [key for key in keys if key.get("use") in (None, "sig")]
    return signing[0] if len(signing) == 1 else None
