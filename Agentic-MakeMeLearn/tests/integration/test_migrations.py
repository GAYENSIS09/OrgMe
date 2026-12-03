from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]


def _sync_url(url: str) -> str:
    parsed = make_url(url)
    if parsed.drivername not in {"postgresql+asyncpg", "postgresql+psycopg"}:
        pytest.fail("MIGRATION_TEST_DATABASE_URL must use PostgreSQL")
    database_name = (parsed.database or "").casefold()
    if not (database_name.endswith("_test") or database_name.startswith("test_")):
        pytest.fail(
            "MIGRATION_TEST_DATABASE_URL must point to a dedicated test database"
        )
    return parsed.set(drivername="postgresql+psycopg").render_as_string(
        hide_password=False
    )


def _tables(database_url: str) -> set[str]:
    with create_engine(database_url).connect() as connection:
        return set(inspect(connection).get_table_names())


def test_initial_migration_applies_and_rolls_back(monkeypatch):
    database_url = os.environ.get("MIGRATION_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set MIGRATION_TEST_DATABASE_URL to run migration integration checks")
    regular_test_url = os.environ.get("TEST_DATABASE_URL")
    if regular_test_url and make_url(regular_test_url).database == make_url(database_url).database:
        pytest.fail("Migration and application tests require separate PostgreSQL databases")
    sync_url = _sync_url(database_url)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", database_url)

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))

    if "alembic_version" in _tables(sync_url):
        command.downgrade(config, "base")
    command.upgrade(config, "head")
    tables = _tables(sync_url)
    assert {
        "users",
        "goals",
        "roadmaps",
        "activities",
        "activity_notes",
        "calendar_events",
        "schedule_revisions",
        "resources",
        "outbox_events",
        "reminders",
        "notifications",
    } <= tables
    assert "quizzes" not in tables
    assert "quiz_attempts" not in tables
    with create_engine(sync_url).connect() as connection:
        note_columns = {
            column["name"]
            for column in inspect(connection).get_columns("activity_notes")
        }
    assert "title" in note_columns

    command.downgrade(config, "base")
    assert "activities" not in _tables(sync_url)
