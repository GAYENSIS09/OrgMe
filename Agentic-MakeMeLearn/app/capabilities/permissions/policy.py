"""Explicit tool permissions for agents."""

from __future__ import annotations

from app.core.exceptions import PermissionDeniedError

_TOOL_POLICY: dict[str, frozenset[str]] = {
    "general": frozenset(
        {
            "create_goal",
            "generate_roadmap",
            "list_goals",
            "list_roadmaps",
            "read_preferences",
            "read_profile",
            "read_resource",
            "remember",
            "recall_memory",
            "schedule_roadmap",
            "create_event",
            "cancel_event",
            "reset_schedule",
            "search_web",
        }
    ),
    "document_analyst": frozenset({"read_resource", "analyze_pdf"}),
    "learning_designer": frozenset(
        {
            "read_profile",
            "read_preferences",
            "read_resource",
            "search_web",
            "generate_roadmap",
            "list_goals",
            "create_goal",
            "add_note",
        }
    ),
    "planner": frozenset(
        {
            "read_preferences",
            "read_calendar",
            "list_roadmaps",
            "schedule_roadmap",
            "create_reminder",
            "create_event",
            "cancel_event",
            "reset_schedule",
        }
    ),
    "supervisor": frozenset(
        {
            "read_resource",
            "search_web",
            "list_goals",
            "create_goal",
            "generate_roadmap",
            "list_roadmaps",
            "schedule_roadmap",
            "create_event",
            "cancel_event",
            "reset_schedule",
            "confirm_activity",
            "add_note",
            "remember",
            "recall_memory",
        }
    ),
}

_SENSITIVE_TOOLS = frozenset(
    {
        "schedule_roadmap",
        "reset_schedule",
        "confirm_activity",
        "add_note",
    }
)


class ToolPolicy:
    def authorize(self, agent_name: str, tool_name: str) -> None:
        allowed = _TOOL_POLICY.get(agent_name, frozenset())
        if tool_name not in allowed:
            raise PermissionDeniedError(
                f"Agent '{agent_name}' cannot use tool '{tool_name}'"
            )

    def requires_approval(self, tool_name: str) -> bool:
        return tool_name in _SENSITIVE_TOOLS

    def tools_for(self, agent_name: str) -> list[str]:
        return sorted(_TOOL_POLICY.get(agent_name, frozenset()))


tool_policy = ToolPolicy()
