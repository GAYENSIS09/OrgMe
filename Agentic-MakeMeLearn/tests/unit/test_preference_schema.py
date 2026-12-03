"""Preference schema must accept ORM/attribute objects.

The API returns preferences straight from the database model, so the input
schema needs ``from_attributes``; without it Pydantic rejects the row and every
``GET /preferences`` call fails with a 500.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.schemas.preference import PreferenceInput


def test_preference_input_accepts_attribute_object() -> None:
    row = SimpleNamespace(
        language="fr",
        tone="neutral",
        timezone="Africa/Dakar",
        preferred_windows=[],
        formats=[],
        quiet_hours={},
        weekly_availability={},
        min_session_min=15,
        max_session_min=60,
        break_after_min=0,
        break_duration_min=10,
        weekly_goal_minutes=300,
        reminders_enabled=True,
        motivation_opt_in=True,
        motivation_frequency_per_week=2,
    )

    preferences = PreferenceInput.model_validate(row)

    assert preferences.timezone == "Africa/Dakar"
    assert preferences.weekly_goal_minutes == 300


def test_preference_input_still_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        PreferenceInput.model_validate({"timezone": "UTC", "unknown": 1})
