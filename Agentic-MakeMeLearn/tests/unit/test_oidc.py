from __future__ import annotations

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.services.oidc_service import OIDCService

_ISSUER = "https://idp.example.test"
_CLIENT_ID = "mobile-client"
_KEY_ID = "test-key"


def _keys() -> tuple[object, dict]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    public_jwk.update({"kid": _KEY_ID, "use": "sig", "alg": "RS256"})
    return private_key, public_jwk


def _settings(**overrides) -> Settings:
    values = {
        "app_env": "test",
        "secret_key": "unit-test-secret-key-with-sufficient-length",
        "oidc_enabled": True,
        "oidc_issuer": _ISSUER,
        "oidc_client_id": _CLIENT_ID,
        "oidc_redirect_uri": "com.example.app:/oauth2redirect",
    }
    values.update(overrides)
    return Settings(**values)


def _id_token(private_key, *, nonce: str = "nonce-1", **claims) -> str:
    payload = {
        "iss": _ISSUER,
        "aud": _CLIENT_ID,
        "sub": "provider-user-1",
        "email": "Learner@Example.test",
        "email_verified": True,
        "name": "Awa Diop",
        "nonce": nonce,
        "iat": 1_700_000_000,
        "exp": 4_102_444_800,
    }
    payload.update(claims)
    return jwt.encode(
        payload, private_key, algorithm="RS256", headers={"kid": _KEY_ID}
    )


def _service(private_key, public_jwk, *, token_overrides=None) -> OIDCService:
    seen: dict[str, dict] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": _ISSUER,
                    "authorization_endpoint": f"{_ISSUER}/authorize",
                    "token_endpoint": f"{_ISSUER}/token",
                    "jwks_uri": f"{_ISSUER}/jwks",
                },
            )
        if request.url.path == "/jwks":
            return httpx.Response(200, json={"keys": [public_jwk]})
        if request.url.path == "/token":
            seen["form"] = {
                key: value
                for key, value in httpx.QueryParams(
                    request.content.decode()
                ).multi_items()
            }
            payload = {"id_token": _id_token(private_key, **(token_overrides or {}))}
            return httpx.Response(200, json=payload)
        return httpx.Response(404)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    service = OIDCService(_settings(), client=client)
    service.seen = seen  # type: ignore[attr-defined]
    return service


@pytest.mark.asyncio
async def test_exchange_returns_verified_identity():
    private_key, public_jwk = _keys()
    service = _service(private_key, public_jwk)

    identity = await service.exchange_code(
        code="authorization-code", code_verifier="v" * 64, nonce="nonce-1"
    )

    assert identity.subject == "provider-user-1"
    assert identity.email == "learner@example.test"
    assert identity.name == "Awa Diop"
    form = service.seen["form"]  # type: ignore[attr-defined]
    assert form["grant_type"] == "authorization_code"
    assert form["code"] == "authorization-code"
    assert form["code_verifier"] == "v" * 64
    assert form["client_id"] == _CLIENT_ID


@pytest.mark.asyncio
async def test_exchange_rejects_nonce_mismatch():
    private_key, public_jwk = _keys()
    service = _service(private_key, public_jwk)

    with pytest.raises(AuthenticationError):
        await service.exchange_code(
            code="authorization-code", code_verifier="v" * 64, nonce="other"
        )


@pytest.mark.asyncio
async def test_exchange_rejects_unverified_email():
    private_key, public_jwk = _keys()
    service = _service(
        private_key, public_jwk, token_overrides={"email_verified": False}
    )

    with pytest.raises(AuthenticationError):
        await service.exchange_code(
            code="authorization-code", code_verifier="v" * 64, nonce="nonce-1"
        )


@pytest.mark.asyncio
async def test_exchange_rejects_wrong_audience():
    private_key, public_jwk = _keys()
    service = _service(private_key, public_jwk, token_overrides={"aud": "someone-else"})

    with pytest.raises(AuthenticationError):
        await service.exchange_code(
            code="authorization-code", code_verifier="v" * 64, nonce="nonce-1"
        )


@pytest.mark.asyncio
async def test_exchange_rejects_unsupported_algorithm():
    _, public_jwk = _keys()
    token = jwt.encode(
        {"iss": _ISSUER, "aud": _CLIENT_ID, "sub": "x", "exp": 4_102_444_800},
        "shared-secret-value",
        algorithm="HS256",
        headers={"kid": _KEY_ID},
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": _ISSUER,
                    "authorization_endpoint": f"{_ISSUER}/authorize",
                    "token_endpoint": f"{_ISSUER}/token",
                    "jwks_uri": f"{_ISSUER}/jwks",
                },
            )
        if request.url.path == "/jwks":
            return httpx.Response(200, json={"keys": [public_jwk]})
        return httpx.Response(200, json={"id_token": token})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    service = OIDCService(_settings(), client=client)

    with pytest.raises(AuthenticationError):
        await service.exchange_code(
            code="authorization-code", code_verifier="v" * 64, nonce="nonce-1"
        )
