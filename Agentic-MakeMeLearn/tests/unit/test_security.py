from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import ValidationError as PydanticValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import ValidationError
from app.core.security import (
    create_access_token,
    decode_access_token,
    get_current_user_id,
)


@pytest.fixture
def security_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_NAME", "Agentic-MakeMeLearn-Test")
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key-with-sufficient-length")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_defaults_are_production_hardened(monkeypatch):
    for name in ("APP_ENV", "DEBUG", "SECRET_KEY"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()

    assert settings.app_env == "production"
    assert settings.debug is False
    assert not settings.secret_key


def test_production_requires_an_injected_secret(monkeypatch):
    monkeypatch.delenv("CHECKPOINT_DATABASE_URL", raising=False)
    with pytest.raises(PydanticValidationError):
        Settings(
            app_env="production",
            secret_key="short",
            checkpoint_database_url="postgresql://localhost/checkpoints",
        )
    settings = Settings(app_env="production", secret_key="x" * 40)
    assert settings.checkpoint_database_url is None


def test_production_rejects_inline_database_password():
    with pytest.raises(PydanticValidationError):
        Settings(
            app_env="production",
            secret_key="x" * 40,
            checkpoint_database_url="postgresql://localhost/checkpoints",
            database_url="postgresql+asyncpg://postgres:postgres@localhost/agentic_db",
        )


def test_token_roundtrip(security_env):
    token = create_access_token("user-42", expires_in_seconds=60)
    assert decode_access_token(token) == "user-42"


def test_tampered_token_is_rejected(security_env):
    token = create_access_token("user-42")
    with pytest.raises(ValidationError):
        decode_access_token(token + "tampered")


def test_user_id_header_is_never_an_authentication_factor(security_env, monkeypatch):
    """The former development ``X-User-Id`` shortcut must not authenticate."""

    monkeypatch.setenv("APP_ENV", "development")
    get_settings.cache_clear()

    app = FastAPI()

    @app.exception_handler(ValidationError)
    async def validation_error_handler(_request, exc):
        return JSONResponse(
            status_code=exc.status_code, content={"error": exc.code}
        )

    @app.get("/whoami")
    def whoami(user_id: str = Depends(get_current_user_id)) -> dict[str, str]:
        return {"user_id": user_id}

    client = TestClient(app)
    spoofed = client.get("/whoami", headers={"X-User-Id": "dev-user"})
    assert spoofed.status_code == 401
    assert "dev-user" not in spoofed.text

    token = create_access_token("user-1")
    authenticated = client.get(
        "/whoami", headers={"Authorization": f"Bearer {token}"}
    )
    assert authenticated.status_code == 200
    assert authenticated.json() == {"user_id": "user-1"}


@pytest.mark.asyncio
async def test_test_environment_requires_bearer_token(security_env):
    with pytest.raises(ValidationError):
        await get_current_user_id()
