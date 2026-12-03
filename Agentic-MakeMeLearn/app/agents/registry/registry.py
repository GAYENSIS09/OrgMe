"""Agent registry and discovery."""

from __future__ import annotations

from app.agents.schemas.config import AgentProfile
from app.agents.supervisors.profiles import SUPERVISORS


class AgentRegistry:
    def __init__(self) -> None:
        self._profiles = dict(SUPERVISORS)

    def register(self, profile: AgentProfile) -> None:
        self._profiles[profile.name] = profile

    def get(self, name: str) -> AgentProfile:
        profile = self._profiles.get(name)
        if profile is None:
            from app.core.exceptions import NotFoundError  # pylint: disable=import-outside-toplevel

            raise NotFoundError(f"Unknown agent: {name}")
        return profile

    def list(self) -> list[AgentProfile]:
        return list(self._profiles.values())

    def names(self) -> list[str]:
        return sorted(self._profiles)


agent_registry = AgentRegistry()
