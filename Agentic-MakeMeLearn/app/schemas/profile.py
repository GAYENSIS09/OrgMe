"""Profile, skill and certification schemas used at registration and updates."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.preference import PreferenceInput


class SkillInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=160)
    declared_level: str | None = None
    years_experience: int = Field(default=0, ge=0)


class CertificationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    issuer: str | None = None
    issued_on: date | None = None
    credential_url: str | None = None


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    academic_level: str | None = None
    profession: str | None = None
    experience_years: int = Field(default=0, ge=0)
    bio: str | None = None
    skills: list[SkillInput] = Field(default_factory=list)
    certifications: list[CertificationInput] = Field(default_factory=list)


class UserRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    full_name: str | None = None
    profile: ProfileInput = Field(default_factory=ProfileInput)
    preferences: PreferenceInput = Field(default_factory=PreferenceInput)


class UserRead(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    email: str
    full_name: str | None
    is_active: bool


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    academic_level: str | None = None
    profession: str | None = None
    experience_years: int | None = Field(default=None, ge=0)
    bio: str | None = None
    onboarding_completed: bool | None = None
