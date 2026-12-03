"""Repository for user preferences."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.preference import Preference
from app.repositories.base import UserScopedRepository


class PreferenceRepository(UserScopedRepository[Preference]):
    model = Preference

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)

    async def get_preferences(self) -> Preference | None:
        result = await self.session.execute(
            select(Preference).where(Preference.user_id == self.user_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, **values: object) -> Preference:
        preference = await self.get_preferences()
        if preference is None:
            preference = self.new(**values)
            return await self.add(preference)
        for key, value in values.items():
            setattr(preference, key, value)
        await self.session.flush()
        return preference
