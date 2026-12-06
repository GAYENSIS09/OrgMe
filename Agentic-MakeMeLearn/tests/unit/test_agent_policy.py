from __future__ import annotations

import inspect
import json
from types import SimpleNamespace
from typing import Any, cast

import pytest

from app.agents.supervisors.profiles import SUPERVISORS, load_prompt
from app.capabilities.permissions.policy import ToolPolicy
from app.capabilities.tools.registry import ToolContext, build_tools, sensitive_tools
from app.core.exceptions import PermissionDeniedError
from app.repositories.goal_repository import GoalRepository
from app.services.goal_service import GoalService


def test_policy_authorizes_only_declared_tools() -> None:
    policy = ToolPolicy()
    policy.authorize("learning_designer", "generate_roadmap")
    with pytest.raises(PermissionDeniedError):
        policy.authorize("document_analyst", "generate_roadmap")

    assert policy.requires_approval("generate_roadmap") is False
    assert policy.requires_approval("read_profile") is False
    assert "remember" in policy.tools_for("general")
    assert {"list_goals", "create_goal", "generate_roadmap"}.issubset(
        policy.tools_for("general")
    )
    assert "chat" not in policy.tools_for("general")


def test_workspace_prompts_are_loaded() -> None:
    for name in SUPERVISORS:
        prompt = load_prompt(name)
        assert f"Tu es l'agent {name} de MakeMeLearn." not in prompt
        assert len(prompt) > 100


def test_tools_are_built_from_policy() -> None:
    context = ToolContext(
        session=cast(Any, None), user_id="user-1", storage=cast(Any, None)
    )
    tools = build_tools("planner", context)
    names = {tool.name for tool in tools}
    assert names == {
        "read_preferences",
        "read_calendar",
        "list_roadmaps",
        "schedule_roadmap",
        "create_reminder",
        "create_event",
        "cancel_event",
        "reset_schedule",
    }
    assert sensitive_tools(["reset_schedule"]) == {"reset_schedule": True}
    assert sensitive_tools(["schedule_roadmap", "read_preferences"]) == {
        "schedule_roadmap": True
    }
    schedule = next(tool for tool in tools if tool.name == "schedule_roadmap")
    # The horizon must come from the user's request, never a hidden default.
    assert schedule.args_schema.model_fields["days"].is_required()


def test_general_agent_can_create_a_persisted_roadmap() -> None:
    context = ToolContext(
        session=cast(Any, None), user_id="user-1", storage=cast(Any, None)
    )
    names = {tool.name for tool in build_tools("general", context)}
    assert {"list_goals", "create_goal", "generate_roadmap", "search_web"}.issubset(names)


def test_tool_optional_schema_fields_match_callable_defaults() -> None:
    context = ToolContext(
        session=cast(Any, None), user_id="user-1", storage=cast(Any, None)
    )
    agents = ("general", "document_analyst", "learning_designer", "planner", "supervisor")
    tools = {
        tool.name: tool
        for agent in agents
        for tool in build_tools(agent, context)
    }

    for tool in tools.values():
        parameters = inspect.signature(tool.coroutine).parameters
        for name, field in tool.args_schema.model_fields.items():
            assert name in parameters, f"{tool.name} schema has unknown parameter {name}"
            if not field.is_required():
                assert parameters[name].default is not inspect.Parameter.empty, (
                    f"{tool.name}.{name} is optional in the schema but required by the callable"
                )


@pytest.mark.asyncio
async def test_create_goal_tool_uses_goal_service_constructor(monkeypatch) -> None:
    context = ToolContext(
        session=cast(Any, None), user_id="user-1", storage=cast(Any, None)
    )

    async def fake_create(_service, payload):
        return SimpleNamespace(id="goal-1", title=payload.title, domain=payload.domain)

    async def fake_get(_repository, goal_id):
        return SimpleNamespace(id=goal_id)

    monkeypatch.setattr(GoalService, "create", fake_create)
    monkeypatch.setattr(GoalRepository, "get", fake_get)
    tool = next(tool for tool in build_tools("general", context) if tool.name == "create_goal")

    result = await tool.ainvoke({"title": "Préparer mon test", "domain": "learning"})

    assert json.loads(result) == {
        "goal_id": "goal-1",
        "title": "Préparer mon test",
        "domain": "learning",
    }
