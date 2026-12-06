"""DeepAgents graph construction."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

from deepagents import create_deep_agent
from langchain.agents.middleware import AgentMiddleware, SummarizationMiddleware
from langchain.agents.middleware.human_in_the_loop import InterruptOnConfig
from langchain_core.tools import BaseTool

from app.agents.schemas.config import AgentProfile
from app.agents.subagents.specs import deepagents_subagents
from app.capabilities.skills.loader import render_skills

logger = logging.getLogger(__name__)

_SKILLS_BY_PROFILE: dict[str, tuple[str, ...]] = {
    "general": ("research", "document-analysis", "coding"),
    "document_analyst": ("document-analysis",),
    "learning_designer": ("research",),
    "planner": (),
    "supervisor": ("document-analysis", "research"),
}


class ResilientSummarizationMiddleware(SummarizationMiddleware):
    """Best-effort context summarization.

    A summary is an optimization: when its provider is rate-limited or its
    quota is exhausted, the run should continue with the full context instead
    of failing. The base middleware lets that provider error escape and kills
    the whole agent run, so swallow it here and keep going.
    """

    async def abefore_model(self, state: Any, runtime: Any) -> Any:
        try:
            return await super().abefore_model(state, runtime)
        except Exception as exc:  # noqa: BLE001 - summarization must never fail a run
            logger.warning("Context summarization skipped: %s", exc)
            return None


def build_agent(
    profile: AgentProfile,
    *,
    model: Any,
    tools: list[BaseTool],
    checkpointer: Any = None,
    middleware: Sequence[AgentMiddleware[Any, Any]] = (),
    summary_model: Any | None = None,
) -> Any:
    """Compile a DeepAgents graph for one profile and one user-scoped tool set.

    ``create_deep_agent`` returns an already compiled graph; callers must not
    compile it again. Skills relevant to the profile are appended to the
    system prompt, and sensitive tools are paused through native HITL
    middleware.
    """

    skills_prompt = render_skills(_SKILLS_BY_PROFILE.get(profile.name, ()))
    system_prompt = (
        f"{profile.system_prompt}\n\n{skills_prompt}"
        if skills_prompt
        else profile.system_prompt
    )
    # Imported lazily to avoid a package-level cycle: the tool registry also
    # imports the runtime where this builder is used.
    # pylint: disable-next=import-outside-toplevel
    from app.capabilities.tools.registry import sensitive_tools

    interrupt_on: dict[str, bool | InterruptOnConfig] = {}
    interrupt_on.update(sensitive_tools(list(profile.tools)))
    interrupt_on.update(profile.interrupt_on)
    agent_middleware = [
        ResilientSummarizationMiddleware(
            # Summaries get their own route when one is configured: the main
            # model may be a small-TPM free tier that cannot serve both the
            # conversation and the summary request at the same time.
            model=summary_model or model,
            trigger=("tokens", 6000),
            keep=("messages", 10),
        ),
        *middleware,
    ]
    return create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=system_prompt,
        subagents=deepagents_subagents(profile.subagents),
        interrupt_on=interrupt_on or None,
        checkpointer=checkpointer,
        middleware=agent_middleware,
        name=profile.name,
    )


__all__ = ["build_agent"]
