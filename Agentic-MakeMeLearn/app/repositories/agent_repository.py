"""Repository for persisted agent definitions."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agent import AgentDefinition
from app.repositories.base import UserScopedRepository


class AgentDefinitionRepository(UserScopedRepository[AgentDefinition]):
    model = AgentDefinition

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def get_by_name(self, name: str) -> AgentDefinition | None:
        result = await self.session.execute(
            self._base_query().where(AgentDefinition.name == name)
        )
        return result.scalar_one_or_none()

    async def upsert(self, name: str, profile: dict, *, enabled: bool = True) -> AgentDefinition:
        definition = await self.get_by_name(name)
        if definition is None:
            return await self.add(
                self.new(name=name, version=1, profile=profile, enabled=enabled)
            )
        definition.version += 1
        definition.profile = profile
        definition.enabled = enabled
        await self.session.flush()
        return definition
