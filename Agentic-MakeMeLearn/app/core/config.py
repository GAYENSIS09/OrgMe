"""Central application configuration.

The `.env` file is intentionally not loaded here: deployment tooling and the
shell are responsible for injecting environment variables. This keeps tests
deterministic and avoids reading a developer's local secrets implicitly.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRETS = frozenset({"secret", "placeholder", "test"})
_SECRET_PLACEHOLDERS = ("change-me", "changeme", "change_me")
_PLACEHOLDER_PASSWORDS = frozenset(
    {
        "postgres",
        "password",
        "changeme",
        "change-me",
        "change_me",
        "minio",
        "minioadmin",
        "secret",
        "admin",
        "test",
    }
)


class Settings(BaseSettings):
    """Validated environment configuration shared by the backend."""

    model_config = SettingsConfigDict(
        env_file=None,
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Agentic-MakeMeLearn"
    app_env: Literal["development", "test", "production"] = "production"
    debug: bool = False
    # No usable secret is baked into the source tree. Production configuration
    # must provide SECRET_KEY explicitly (see the validator below).
    secret_key: str = ""
    api_prefix: str = "/api/v1"

    # OpenID Connect (Authorization Code + PKCE) used by the mobile app.
    # The app performs the browser leg and posts the authorization code back to
    # ``POST /api/v1/auth/oidc/exchange``; the backend validates the provider's
    # ID token and issues its own short-lived bearer token.
    oidc_enabled: bool = False
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret: str | None = None
    oidc_redirect_uri: str = "com.aistudio.makemelearn.xkrmqp:/oauth2redirect"
    oidc_scopes: str = "openid email profile"
    # Development-only convenience login (never available in production).
    oidc_dev_login: bool = False
    access_token_ttl_seconds: int = 8 * 3600

    database_url: str = "postgresql+asyncpg://postgres@localhost:5432/agentic_db"
    checkpoint_database_url: str | None = None
    redis_url: str = "redis://localhost:6380/0"

    storage_backend: Literal["filesystem", "s3"] = "filesystem"
    storage_local_root: Path = Field(default=Path("storage/uploads"))
    storage_bucket: str = "agentic-files"
    storage_endpoint: str | None = None
    storage_access_key: str | None = None
    storage_secret_key: str | None = None
    max_upload_mb: int = 25
    audit_retention_days: int = 90

    default_timezone: str = "UTC"
    openai_api_key: str | None = None
    model_name: str | None = None
    model_provider: str | None = None
    vision_model: str | None = None
    transcription_model: str = "whisper-1"
    # Model used by context summarization. When unset, the runtime prefers a
    # provider different from the main agent model so one exhausted quota does
    # not break both the conversation and its summaries.
    summarization_model: str | None = None

    # Optional keys for the provider registry in ``app.models.providers``.
    # They are read from the process environment by pydantic-settings; no
    # ``.env`` file is ever loaded.
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    nvidia_api_key: str | None = None
    openrouter_api_key: str | None = None
    cloudflare_api_key: str | None = None
    cloudflare_account_id: str | None = None
    tavily_api_key: str | None = None

    calendar_oauth_token_secret: str | None = None

    langsmith_tracing: bool = False
    langsmith_api_key: str | None = None

    @model_validator(mode="after")
    def _validate_production_configuration(self) -> Settings:
        """Refuse incomplete or insecure configuration in production.

        A bare ``Settings()`` is still constructible for import-time consumers
        (tools, tests), and a standalone ``DATABASE_URL`` override (migrations)
        does not constitute a production deployment. As soon as deployment
        settings are supplied, production must be fully configured: an injected
        secret and a PostgreSQL database URL without an embedded hardcoded
        password. Checkpoints use that URL unless another PostgreSQL URL is
        explicitly configured.
        """

        configured = self.model_fields_set - {"database_url"}
        if self.app_env != "production" or not configured:
            return self

        secret = self.secret_key.strip()
        normalized_secret = secret.casefold()
        if (
            len(secret) < 32
            or any(marker in normalized_secret for marker in _SECRET_PLACEHOLDERS)
            or normalized_secret in _PLACEHOLDER_SECRETS
        ):
            raise ValueError(
                "SECRET_KEY must be at least 32 characters and not a placeholder "
                "when APP_ENV=production"
            )
        if self.oidc_enabled and (not self.oidc_issuer or not self.oidc_client_id):
            raise ValueError(
                "OIDC_ISSUER and OIDC_CLIENT_ID are required when OIDC_ENABLED=true"
            )

        parsed = urlsplit(self.database_url)
        username = unquote(parsed.username or "").casefold()
        password = unquote(parsed.password or "")
        if password and (
            password.casefold() in _PLACEHOLDER_PASSWORDS
            or password.casefold() == username
            or len(password) < 12
        ):
            raise ValueError(
                "DATABASE_URL must not contain a hardcoded password when "
                "APP_ENV=production; inject credentials from the environment"
            )
        return self

    @field_validator("max_upload_mb")
    @classmethod
    def _positive_upload_limit(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("MAX_UPLOAD_MB must be greater than zero")
        return value

    @field_validator("database_url")
    @classmethod
    def _postgres_database_only(cls, value: str) -> str:
        if not value.startswith(("postgresql+asyncpg://", "postgresql+psycopg://")):
            raise ValueError(
                "DATABASE_URL must use PostgreSQL with asyncpg or psycopg"
            )
        return value

    @field_validator("checkpoint_database_url")
    @classmethod
    def _postgres_checkpoint_only(cls, value: str | None) -> str | None:
        if value and not value.startswith(
            (
                "postgresql://",
                "postgresql+asyncpg://",
                "postgresql+psycopg://",
                "postgres://",
            )
        ):
            raise ValueError("CHECKPOINT_DATABASE_URL must use PostgreSQL")
        return value

    @field_validator("storage_local_root", mode="before")
    @classmethod
    def _coerce_path(cls, value: object) -> Path:
        if isinstance(value, Path):
            return value
        if isinstance(value, (str, os.PathLike)):
            return Path(value)
        raise ValueError("STORAGE_LOCAL_ROOT must be a filesystem path")

    @property
    def oidc_configured(self) -> bool:
        """Whether a browser-based OIDC login can be offered."""

        return bool(self.oidc_enabled and self.oidc_issuer and self.oidc_client_id)

    @property
    def oidc_scope_list(self) -> list[str]:
        return [scope for scope in self.oidc_scopes.split() if scope]

    @property
    def dev_login_enabled(self) -> bool:
        """Allow the development-only email login.

        The switch is deliberately ignored in production, even if the
        environment variable was flipped by mistake.
        """

        return self.oidc_dev_login and self.app_env in {"development", "test"}

    @property
    def max_upload_bytes(self) -> int:
        """Maximum accepted upload size, in bytes."""

        return self.max_upload_mb * 1024 * 1024

    @property
    def sync_database_url(self) -> str:
        """URL used by Alembic, which runs with a synchronous driver."""

        if self.database_url.startswith("postgresql+asyncpg://"):
            return self.database_url.replace(
                "postgresql+asyncpg://", "postgresql+psycopg://", 1
            )
        return self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()
