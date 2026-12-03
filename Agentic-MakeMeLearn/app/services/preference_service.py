"""Preference service, consulted during every user interaction."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.db.models.preference import Preference
from app.repositories.preference_repository import PreferenceRepository
from app.schemas.preference import PreferenceInput, PreferenceUpdate


class PreferenceService:
    def __init__(
        self,
        session: AsyncSession,
        user_id: str,
        preferences: PreferenceRepository | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.preferences = preferences or PreferenceRepository(session, user_id)

    async def get_or_create(self) -> Preference:
        preference = await self.preferences.get_preferences()
        if preference is None:
            preference = await self.preferences.upsert(
                **PreferenceInput().model_dump()
            )
            await self.session.commit()
        return preference

    async def update(self, patch: PreferenceUpdate) -> Preference:
        current = await self.get_or_create()
        values = patch.model_dump(exclude_unset=True, exclude_none=True)
        merged = {
            "min_session_min": current.min_session_min,
            "max_session_min": current.max_session_min,
            **values,
        }
        if merged["min_session_min"] > merged["max_session_min"]:
            raise ValidationError(
                "min_session_min cannot be greater than max_session_min"
            )
        preference = await self.preferences.upsert(**values)
        await self.session.commit()
        return preference

    async def effective(self) -> dict:
        preference = await self.get_or_create()
        return {
            "language": preference.language,
            "tone": preference.tone,
            "timezone": preference.timezone,
            "preferred_windows": preference.preferred_windows,
            "formats": preference.formats,
            "quiet_hours": preference.quiet_hours,
            "weekly_availability": getattr(preference, "weekly_availability", None) or {},
            "min_session_min": preference.min_session_min,
            "max_session_min": preference.max_session_min,
            "break_after_min": getattr(preference, "break_after_min", None) or 0,
            "break_duration_min": getattr(preference, "break_duration_min", None) or 10,
            "weekly_goal_minutes": (
                getattr(preference, "weekly_goal_minutes", None) or 300
            ),
            "reminders_enabled": preference.reminders_enabled,
            "motivation_opt_in": preference.motivation_opt_in,
            "motivation_frequency_per_week": preference.motivation_frequency_per_week,
        }
