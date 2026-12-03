"""Registration service: identity, profile and default preferences."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ConflictError, ValidationError
from app.db.models.user import User
from app.repositories.profile_repository import ProfileRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.user_repository import UserRepository
from app.schemas.preference import PreferenceInput
from app.schemas.profile import UserRegister


class UserService:
    def __init__(self, session: AsyncSession, users: UserRepository) -> None:
        self.session = session
        self.users = users

    async def get(self, user_id: str) -> User:
        """Return an active user or raise a 401 for unknown/disabled accounts."""

        user = await self.users.get(user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("Unknown or disabled account")
        return user

    async def ensure_identity_user(
        self,
        *,
        subject: str,
        email: str,
        full_name: str | None = None,
    ) -> User:
        """Find or create the local user behind a verified OIDC identity.

        The opaque provider subject is the stable key. An existing local account
        with the same verified email is linked instead of duplicated.
        """

        subject = subject.strip()
        if not subject:
            raise AuthenticationError("The identity provider returned no subject")
        normalized_email = _normalize_email(email)

        user = await self.users.get_by_subject(subject)
        if user is None:
            user = await self.users.get_by_email(normalized_email)
            if user is not None and user.auth_subject and user.auth_subject != subject:
                raise ConflictError(
                    "This email address is already linked to another identity"
                )
            if user is None:
                user = await self.users.add(
                    User(email=normalized_email, full_name=full_name)
                )
                await self._ensure_defaults(user.id)
            user.auth_subject = subject

        await self._apply_profile(user, normalized_email, full_name)
        return await self._commit(user)

    async def ensure_email_user(
        self, *, email: str, full_name: str | None = None
    ) -> User:
        """Find or create a user by email for the development-only login."""

        normalized_email = _normalize_email(email)
        user = await self.users.get_by_email(normalized_email)
        if user is None:
            user = await self.users.add(
                User(email=normalized_email, full_name=full_name)
            )
            await self._ensure_defaults(user.id)
        await self._apply_profile(user, normalized_email, full_name)
        return await self._commit(user)

    async def _apply_profile(
        self, user: User, email: str, full_name: str | None
    ) -> None:
        if not user.is_active:
            raise AuthenticationError("This account is disabled")
        if email != user.email:
            existing = await self.users.get_by_email(email)
            if existing is not None and existing.id != user.id:
                raise ConflictError("This email address is already in use")
            user.email = email
        if full_name and full_name != user.full_name:
            user.full_name = full_name

    async def _ensure_defaults(self, user_id: str) -> None:
        profiles = ProfileRepository(self.session, user_id)
        await profiles.upsert_profile(experience_years=0, onboarding_completed=False)
        preferences = PreferenceRepository(self.session, user_id)
        await preferences.upsert(**PreferenceInput().model_dump())

    async def _commit(self, user: User) -> User:
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def register(self, payload: UserRegister) -> User:
        email = payload.email.strip().lower()
        if await self.users.get_by_email(email):
            raise ConflictError("A user with this email already exists")

        user = await self.users.add(User(email=email, full_name=payload.full_name))

        profiles = ProfileRepository(self.session, user.id)
        profile_data = payload.profile.model_dump(exclude={"skills", "certifications"})
        await profiles.upsert_profile(**profile_data, onboarding_completed=True)

        for skill in payload.profile.skills:
            await profiles.add_skill(
                skill.name,
                declared_level=skill.declared_level,
                years_experience=skill.years_experience,
            )
        for certification in payload.profile.certifications:
            await profiles.add_certification(
                **certification.model_dump(exclude_none=True)
            )

        preferences = PreferenceRepository(self.session, user.id)
        await preferences.upsert(**payload.preferences.model_dump())

        await self.session.commit()
        return user


def _normalize_email(email: str) -> str:
    normalized = (email or "").strip().lower()
    if "@" not in normalized or len(normalized) < 3:
        raise ValidationError("A valid email address is required")
    return normalized
