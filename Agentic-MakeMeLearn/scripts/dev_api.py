"""Local development launcher for the API.

The application itself deliberately never reads ``.env`` (deployment tooling is
responsible for injecting configuration). This script is that tooling for a
developer workstation:

* loads the repository ``.env`` so provider keys keep working;
* forces a development environment with the passwordless dev login enabled;
* uses PostgreSQL for application data and LangGraph checkpoints;
* applies Alembic migrations;
* selects an event loop compatible with Psycopg (including on Windows);
* starts Uvicorn on ``127.0.0.1:8000``, which the Android emulator reaches at
  ``http://10.0.2.2:8000/``.

Usage::

    python scripts/dev_api.py
    python scripts/dev_api.py --reload
    python scripts/dev_api.py --database-url postgresql+asyncpg://user:pass@host/db

Anything already present in the process environment wins over ``.env``; the
database and development-login switches are the only values this script sets
explicitly.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_POSTGRES = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/agentic_db"
)

DEV_SECRET = "dev-only-secret-key-please-change-me-0123456789"


def load_dotenv(path: Path) -> None:
    """Populate ``os.environ`` from a simple ``KEY=VALUE`` file."""

    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)

        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def apply_postgres_password(
    database_url: str,
    password: str | None,
) -> str:
    """Apply POSTGRES_PASSWORD to a PostgreSQL URL.

    This avoids requiring ``.env`` variable interpolation.
    """

    if not password:
        return database_url

    parsed = urlsplit(database_url)

    if not parsed.username:
        return database_url

    host = parsed.netloc.rsplit("@", 1)[-1]

    userinfo = (
        quote(unquote(parsed.username), safe="")
        + ":"
        + quote(password, safe="")
    )

    return urlunsplit(
        (
            parsed.scheme,
            f"{userinfo}@{host}",
            parsed.path,
            parsed.query,
            parsed.fragment,
        )
    )


def redact_database_url(database_url: str) -> str:
    """Hide any embedded database password in launcher output."""

    parsed = urlsplit(database_url)

    if parsed.password is None:
        return database_url

    host = parsed.netloc.rsplit("@", 1)[-1]
    username = quote(parsed.username or "", safe="")

    return urlunsplit(
        (
            parsed.scheme,
            f"{username}:***@{host}",
            parsed.path,
            parsed.query,
            parsed.fragment,
        )
    )


def build_environment(
    database_url: str | None,
) -> dict[str, str]:
    """Build the environment used by the development API process."""

    env = dict(os.environ)

    env["APP_ENV"] = "development"
    env["DEBUG"] = "true"
    env["SECRET_KEY"] = env.get("SECRET_KEY") or DEV_SECRET

    resolved_database = (
        database_url
        or env.get("DATABASE_URL")
        or DEFAULT_POSTGRES
    )

    resolved_database = apply_postgres_password(
        resolved_database,
        env.get("POSTGRES_PASSWORD"),
    )

    if not resolved_database.startswith(
        (
            "postgresql+asyncpg://",
            "postgresql+psycopg://",
        )
    ):
        raise ValueError(
            "The development launcher requires a PostgreSQL DATABASE_URL"
        )

    env["DATABASE_URL"] = resolved_database

    checkpoint_database = (
        env.get("CHECKPOINT_DATABASE_URL")
        or resolved_database
    )

    checkpoint_database = apply_postgres_password(
        checkpoint_database,
        env.get("POSTGRES_PASSWORD"),
    )

    if not checkpoint_database.startswith(
        (
            "postgresql://",
            "postgresql+asyncpg://",
            "postgresql+psycopg://",
            "postgres://",
        )
    ):
        raise ValueError(
            "The development checkpoint store must use PostgreSQL"
        )

    env["CHECKPOINT_DATABASE_URL"] = checkpoint_database

    env.setdefault(
        "STORAGE_LOCAL_ROOT",
        str(ROOT / "storage" / "uploads"),
    )

    # Browser OIDC stays off until a provider is configured.
    # Development login is used by the mobile application locally.
    env.setdefault("OIDC_ENABLED", "false")
    env["OIDC_DEV_LOGIN"] = "true"

    env.setdefault("PYTHONPATH", str(ROOT))

    return env


def run(
    command: list[str],
    env: dict[str, str],
) -> None:
    """Run a subprocess from the repository root."""

    subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        check=True,
    )


def main() -> int:
    """Configure and start the local development API."""

    parser = argparse.ArgumentParser(
        description=__doc__,
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
    )

    parser.add_argument(
        "--reload",
        action="store_true",
        help="enable auto-reload",
    )

    parser.add_argument(
        "--database-url",
        default=None,
        help=(
            "PostgreSQL SQLAlchemy URL to use "
            "for the application database"
        ),
    )

    parser.add_argument(
        "--skip-migrations",
        action="store_true",
        help=(
            "start the API without running "
            "`alembic upgrade head` first"
        ),
    )

    args = parser.parse_args()

    # Load environment configuration before creating the subprocess.
    load_dotenv(ROOT / ".env")
    env = build_environment(args.database_url)

    python = sys.executable

    print(
        "[dev] database: "
        f"{redact_database_url(env['DATABASE_URL'])}"
    )

    print(
        "[dev] checkpoint database: "
        f"{redact_database_url(env['CHECKPOINT_DATABASE_URL'])}"
    )

    print(
        f"[dev] dev login: "
        f"{env['OIDC_DEV_LOGIN']} "
        f"(APP_ENV={env['APP_ENV']})"
    )

    if not args.skip_migrations:
        run(
            [
                python,
                "-m",
                "alembic",
                "upgrade",
                "head",
            ],
            env,
        )

    command = [
        python,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
        "--loop",
        "app.core.event_loop:selector_loop_factory",
    ]

    if args.reload:
        command.append("--reload")

    print(
        f"[dev] API: "
        f"http://{args.host}:{args.port} "
        "(docs at /docs)"
    )

    run(command, env)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
