"""Declarative DeepAgents subagent specifications."""

from __future__ import annotations

from deepagents import SubAgent

from app.agents.schemas.config import AgentProfile
from app.agents.supervisors.profiles import SUPERVISORS

SUBAGENT_PROFILES: dict[str, AgentProfile] = {
    "document_analyst": SUPERVISORS["document_analyst"],
    "learning_designer": SUPERVISORS["learning_designer"],
    "planner": SUPERVISORS["planner"],
    "reviewer": AgentProfile(
        name="reviewer",
        description="Vérifie la cohérence d'un parcours et signale les incohérences.",
        system_prompt=(
            "Tu es un relecteur pédagogique. Vérifie les objectifs, les dépendances "
            "et la faisabilité des parcours proposés. Ne modifie jamais les données."
        ),
    ),
}


def deepagents_subagents(names: list[str]) -> list[SubAgent]:
    """Convert profiles to the declarative ``SubAgent`` shape."""

    result: list[SubAgent] = []
    for name in names:
        profile = SUBAGENT_PROFILES.get(name)
        if profile is None:
            continue
        spec: SubAgent = {
            "name": profile.name,
            "description": profile.description,
            "system_prompt": profile.system_prompt,
            "mode": "fork",
        }
        result.append(spec)
    return result
