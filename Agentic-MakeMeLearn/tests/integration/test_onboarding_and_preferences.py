from __future__ import annotations

from uuid import uuid4

import pytest

from app.core.exceptions import ValidationError
from app.db.models.preference import Preference
from app.db.models.user import User
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.schemas.preference import PreferenceUpdate
from app.schemas.profile import (
    CertificationInput,
    ProfileInput,
    ProfileUpdate,
    SkillInput,
    UserRegister,
)
from app.services.preference_service import PreferenceService
from app.services.profile_service import ProfileService
from app.services.user_service import UserService


async def test_registration_creates_profile_skills_certifications_and_preferences(
    session, user
):
    payload = UserRegister(
        email=f"registered-{uuid4().hex}@example.test",
        full_name="Ada Student",
        profile=ProfileInput(
            academic_level="licence",
            profession="développeuse",
            experience_years=3,
            bio="Apprend Python",
            skills=[SkillInput(name="Python", declared_level="intermédiaire", years_experience=2)],
            certifications=[CertificationInput(name="AWS Cloud", issuer="AWS")],
        ),
    )

    registered = await UserService(session, UserRepository(session)).register(payload)

    profiles = ProfileRepository(session, registered.id)
    profile = await profiles.get_profile()
    assert profile is not None
    assert profile.academic_level == "licence"
    assert profile.onboarding_completed is True

    skills = await profiles.list_skills()
    assert [skill.name for skill in skills] == ["Python"]

    certifications = await profiles.list_certifications()
    assert [item.name for item in certifications] == ["AWS Cloud"]

    preferences = await PreferenceRepository(session, registered.id).get_preferences()
    assert preferences is not None
    assert preferences.language == "fr"
    assert preferences.max_session_min == 60


async def test_profile_and_preferences_can_be_updated_through_services(session, user):
    profile_service = ProfileService(session, user.id)
    profile = await profile_service.update(ProfileUpdate(profession="ingénieure"))
    assert profile.profession == "ingénieure"

    preference_service = PreferenceService(session, user.id)
    preference = await preference_service.update(
        PreferenceUpdate(timezone="Africa/Dakar", max_session_min=45)
    )
    assert preference.timezone == "Africa/Dakar"
    assert preference.max_session_min == 45

    effective = await preference_service.effective()
    assert effective["timezone"] == "Africa/Dakar"
    assert effective["min_session_min"] == 15


async def test_invalid_session_window_is_rejected(session, user):
    service = PreferenceService(session, user.id)
    with pytest.raises(ValidationError):
        await service.update(
            PreferenceUpdate(min_session_min=120, max_session_min=60)
        )


async def test_profile_service_is_scoped_to_its_user(session, user):
    other = await UserRepository(session).add(
        User(email=f"other-{uuid4().hex}@example.test")
    )
    await session.commit()

    own_profile = await ProfileService(session, user.id).complete_onboarding()
    other_profile = await ProfileService(session, other.id).get()

    assert own_profile.user_id == user.id
    assert other_profile is None
    assert isinstance(own_profile.user_id, str)
    assert Preference.__tablename__ == "preferences"
