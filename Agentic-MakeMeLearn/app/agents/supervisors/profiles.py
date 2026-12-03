"""Declarative agent profiles backed by workspace prompts."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from app.agents.schemas.config import AgentProfile

_PROMPTS = Path(__file__).resolve().parents[1] / "prompts" / "system"


@cache
def load_prompt(name: str) -> str:
    path = _PROMPTS / f"{name}.md"
    if not path.is_file():
        return f"Tu es l'agent {name} de MakeMeLearn."
    return path.read_text(encoding="utf-8")


SUPERVISORS: dict[str, AgentProfile] = {
    "general": AgentProfile(
        name="general",
        description="Assistant général pour toutes les demandes utilisateur.",
        system_prompt=load_prompt("general"),
        tools=[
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
            "search_web",
        ],
    ),
    "document_analyst": AgentProfile(
        name="document_analyst",
        description="Analyse les PDF et produit des segments référencés par page.",
        system_prompt=load_prompt("document_analyst"),
        tools=["read_resource", "analyze_pdf"],
    ),
    "learning_designer": AgentProfile(
        name="learning_designer",
        description="Conçoit un parcours pédagogique versionné à partir d'un objectif.",
        system_prompt=load_prompt("learning_designer"),
        tools=[
            "read_profile",
            "read_preferences",
            "read_resource",
            "search_web",
            "list_goals",
            "create_goal",
            "generate_roadmap",
            "list_roadmaps",
            "add_note",
        ],
        interrupt_on={"add_note": True},
    ),
    "planner": AgentProfile(
        name="planner",
        description="Place les activités dans le calendrier en préservant les créneaux fixes.",
        system_prompt=load_prompt("planner"),
        tools=[
            "read_preferences",
            "read_calendar",
            "list_roadmaps",
            "schedule_roadmap",
            "create_reminder",
        ],
        interrupt_on={"schedule_roadmap": True},
    ),
    "supervisor": AgentProfile(
        name="supervisor",
        description="Coordonne l'analyse, la conception et la planification.",
        system_prompt=load_prompt("supervisor"),
        tools=[
            "read_resource",
            "search_web",
            "list_goals",
            "create_goal",
            "generate_roadmap",
            "list_roadmaps",
            "schedule_roadmap",
            "confirm_activity",
            "add_note",
            "remember",
            "recall_memory",
        ],
        subagents=["document_analyst", "learning_designer", "planner", "reviewer"],
        interrupt_on={
            "schedule_roadmap": True,
            "confirm_activity": True,
            "add_note": True,
        },
    ),
}
