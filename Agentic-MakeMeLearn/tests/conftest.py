"""Shared fixtures backed by an isolated PostgreSQL test database."""

from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid4

import pytest
from langchain_core.language_models.base import LanguageModelInput
from langchain_core.language_models.fake_chat_models import FakeChatModel
from langchain_core.messages import AIMessage, convert_to_messages
from langchain_core.outputs import ChatGeneration, ChatResult
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine

from app.agents.runtime.checkpointer import checkpointer_session
from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings
from app.db.base import Base
from app.db.models.user import User
from app.db.session import dispose_engine, get_session_factory, init_db, reset_db
from app.repositories.user_repository import UserRepository

if sys.platform == "win32":
    # Psycopg's async mode cannot run on Windows' default ProactorEventLoop.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


class StaticChatModel(FakeChatModel):
    """Test-only chat model with a fixed reply and tool-binding support."""

    content: str

    def bind_tools(self, tools: Any, *, tool_choice: Any = None, **kwargs: Any) -> Any:
        return self

    def _call(
        self,
        messages: list[Any],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> str:
        return self.content

    async def _agenerate(
        self,
        messages: LanguageModelInput,
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        convert_to_messages(messages)
        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content=self.content))]
        )


@pytest.fixture
def fake_model():
    """Return a factory for deterministic test-only model replies."""

    def build(content: str) -> StaticChatModel:
        return StaticChatModel(content=content)

    return build


@pytest.fixture
def test_database_url() -> str:
    """Return an explicitly configured PostgreSQL database reserved for tests."""

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run tests that require PostgreSQL")
    parsed = make_url(url)
    if parsed.drivername not in {"postgresql+asyncpg", "postgresql+psycopg"}:
        pytest.fail("TEST_DATABASE_URL must use PostgreSQL")
    database_name = (parsed.database or "").casefold()
    if not (database_name.endswith("_test") or database_name.startswith("test_")):
        pytest.fail("TEST_DATABASE_URL must point to a dedicated test database")
    return url


@pytest.fixture
def settings(tmp_path, test_database_url: str) -> Settings:
    return Settings(
        app_name="Agentic-MakeMeLearn-Test",
        app_env="test",
        debug=False,
        secret_key="test-secret-key",
        database_url=test_database_url,
        storage_backend="filesystem",
        storage_local_root=tmp_path / "uploads",
        max_upload_mb=1,
        default_timezone="UTC",
    )


@pytest.fixture
async def engine(settings: Settings) -> AsyncIterator[AsyncEngine]:
    reset_db()
    created = init_db(settings.database_url, echo=False)
    async with created.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    yield created
    async with created.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await dispose_engine()


@pytest.fixture
async def session(engine: AsyncEngine):
    factory = get_session_factory()
    async with factory() as session_:
        yield session_


@pytest.fixture
async def checkpoint_saver(settings: Settings, engine: AsyncEngine):
    async with checkpointer_session(settings) as saver:
        yield saver


@pytest.fixture
def storage(settings: Settings) -> FilesystemBackend:
    return FilesystemBackend(settings.storage_local_root)


@pytest.fixture
async def user(session):
    created = await UserRepository(session).add(
        User(email=f"user-{uuid4().hex}@example.test", full_name="Test User")
    )
    await session.commit()
    return created
