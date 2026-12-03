from __future__ import annotations

import asyncio
from typing import TypedDict
from uuid import uuid4

import pytest
from langgraph.graph import END, START, StateGraph

from app.agents.runtime.checkpointer import Checkpointer, checkpointer_session
from app.core.config import Settings
from scripts.dev_api import build_environment


class CheckpointState(TypedDict):
    value: str


def _persist_state(state: CheckpointState) -> dict[str, str]:
    return {"value": state["value"]}


def _build_graph():
    builder = StateGraph(CheckpointState)
    builder.add_node("persist", _persist_state)
    builder.add_edge(START, "persist")
    builder.add_edge("persist", END)
    return builder


@pytest.mark.asyncio
async def test_postgres_checkpoint_survives_saver_reopen(test_database_url: str):
    settings = Settings(
        app_env="test",
        database_url=test_database_url,
        checkpoint_database_url=test_database_url,
    )
    config = {"configurable": {"thread_id": f"restored-{uuid4().hex}"}}
    builder = _build_graph()

    async with checkpointer_session(settings) as saver:
        await builder.compile(checkpointer=saver).ainvoke(
            {"value": "kept after restart"}, config
        )

    async with checkpointer_session(settings) as saver:
        state = await builder.compile(checkpointer=saver).aget_state(config)

    assert state.values["value"] == "kept after restart"


@pytest.mark.asyncio
async def test_shared_checkpointer_keeps_concurrent_conversations_isolated(
    test_database_url: str,
):
    settings = Settings(
        app_env="test",
        database_url=test_database_url,
        checkpoint_database_url=test_database_url,
    )

    async with Checkpointer(settings) as checkpointer:
        graph = _build_graph().compile(checkpointer=checkpointer.saver)

        async def persist(thread_id: str, value: str) -> str:
            config = {"configurable": {"thread_id": thread_id}}
            await graph.ainvoke({"value": value}, config)
            state = await graph.aget_state(config)
            return state.values["value"]

        results = await asyncio.gather(
            persist(f"first-{uuid4().hex}", "alpha"),
            persist(f"second-{uuid4().hex}", "beta"),
        )

    assert results == ["alpha", "beta"]


def test_checkpointer_rejects_use_before_start():
    settings = Settings(app_env="test", secret_key="test-secret-key")

    with pytest.raises(RuntimeError, match="not started"):
        _ = Checkpointer(settings).saver


def test_development_launcher_uses_postgres_for_both_stores(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("CHECKPOINT_DATABASE_URL", raising=False)
    database_url = "postgresql+asyncpg://postgres:postgres@localhost:5432/agentic_test"
    environment = build_environment(database_url)

    assert environment["DATABASE_URL"] == database_url
    assert environment["CHECKPOINT_DATABASE_URL"] == database_url
