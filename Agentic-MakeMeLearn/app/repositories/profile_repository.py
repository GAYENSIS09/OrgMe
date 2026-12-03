"""Repository for academic/professional profile data."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.profile import Certification, UserProfile, UserSkill
from app.repositories.base import UserScopedRepository


class ProfileRepository(UserScopedRepository[UserProfile]):
    model = UserProfile

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)
        self._skills = UserScopedRepository(session, user_id)
        self._skills.model = UserSkill
        self._certifications = UserScopedRepository(session, user_id)
        self._certifications.model = Certification

    async def get_profile(self) -> UserProfile | None:
        return await self.get_by_user()

    async def get_by_user(self) -> UserProfile | None:
        result = await self.session.execute(
            self._base_query().where(UserProfile.user_id == self.user_id)
        )
        return result.scalar_one_or_none()

    async def upsert_profile(self, **values: object) -> UserProfile:
        profile = await self.get_by_user()
        if profile is None:
            profile = self.new(**values)
            return await self.add(profile)
        for key, value in values.items():
            setattr(profile, key, value)
        await self.session.flush()
        return profile

    async def add_skill(
        self,
        name: str,
        *,
        declared_level: str | None = None,
        years_experience: int = 0,
    ) -> UserSkill:
        skill = self._skills.new(
            name=name,
            declared_level=declared_level,
            years_experience=years_experience,
        )
        return await self._skills.add(skill)

    async def list_skills(self) -> list[UserSkill]:
        return await self._skills.list(order_by=UserSkill.name)

    async def add_certification(self, **values: object) -> Certification:
        certification = self._certifications.new(**values)
        return await self._certifications.add(certification)

    async def list_certifications(self) -> list[Certification]:
        return await self._certifications.list(order_by=Certification.name)
