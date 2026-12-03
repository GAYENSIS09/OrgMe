"""Profile service used at onboarding and for later conversational updates."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.db.models.profile import Certification, UserProfile, UserSkill
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileUpdate


class ProfileService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        profiles: ProfileRepository | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.profiles = profiles or ProfileRepository(session, user_id)

    async def get(self) -> UserProfile | None:
        return await self.profiles.get_profile()

    async def update(self, patch: ProfileUpdate) -> UserProfile:
        values = patch.model_dump(exclude_unset=True)
        if not values:
            raise ValidationError("No profile fields supplied")
        profile = await self.profiles.upsert_profile(**values)
        await self.session.commit()
        return profile

    async def complete_onboarding(self) -> UserProfile:
        profile = await self.profiles.upsert_profile(onboarding_completed=True)
        await self.session.commit()
        return profile

    async def list_skills(self) -> list[UserSkill]:
        return await self.profiles.list_skills()

    async def add_skill(
        self,
        name: str,
        *,
        declared_level: str | None = None,
        years_experience: int = 0,
    ) -> UserSkill:
        skill = await self.profiles.add_skill(
            name,
            declared_level=declared_level,
            years_experience=years_experience,
        )
        await self.session.commit()
        return skill

    async def list_certifications(self) -> list[Certification]:
        return await self.profiles.list_certifications()

    async def add_certification(self, **values: object) -> Certification:
        certification = await self.profiles.add_certification(**values)
        await self.session.commit()
        return certification
