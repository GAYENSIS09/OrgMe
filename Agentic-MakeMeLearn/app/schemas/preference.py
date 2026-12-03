"""Preference schemas."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_WEEKDAY_ALIASES = {
    "lun": "mon",
    "mar": "tue",
    "mer": "wed",
    "jeu": "thu",
    "ven": "fri",
    "sam": "sat",
    "dim": "sun",
}
_CLOCK = re.compile(r"^\d{1,2}:\d{2}$")


def _normalise_days(value: Any) -> list[str] | None:
    """Accept a list, a comma-separated string, or ``None``."""

    if value is None:
        return None
    if isinstance(value, str):
        items = [item.strip() for item in value.split(",") if item.strip()]
    elif isinstance(value, (list, tuple, set)):
        items = [str(item).strip() for item in value if str(item).strip()]
    else:
        raise ValueError("days must be a list or a comma-separated string")
    days: list[str] = []
    for item in items:
        key = item.casefold()
        key = _WEEKDAY_ALIASES.get(key, key[:3])
        if key not in _WEEKDAYS:
            raise ValueError(f"Invalid weekday: {item}")
        if key not in days:
            days.append(key)
    return days or None


def _normalise_weekly_availability(value: Any) -> dict[str, list[str]]:
    """Normalise ``{weekday: [window, ...]}`` with French day aliases accepted."""

    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("weekly_availability must be an object keyed by weekday")
    result: dict[str, list[str]] = {}
    for raw_day, raw_windows in value.items():
        days = _normalise_days(str(raw_day))
        if not days or len(days) != 1:
            raise ValueError(f"Invalid weekday key: {raw_day}")
        if isinstance(raw_windows, str):
            windows = [raw_windows]
        elif isinstance(raw_windows, (list, tuple)):
            windows = [str(item) for item in raw_windows]
        else:
            raise ValueError(f"Invalid windows for {raw_day}")
        for window in windows:
            PreferredWindow.model_validate(window)
        result[days[0]] = windows
    return result


class PreferredWindow(BaseModel):
    """A local-time study window, optionally restricted to weekdays."""

    model_config = ConfigDict(extra="ignore")

    start: str
    end: str
    days: list[str] | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_string(cls, value: Any) -> Any:
        """Parse ``"HH:MM-HH:MM|mon,tue"`` like a typed window."""

        if not isinstance(value, str):
            return value
        clock, separator, suffix = value.partition("|")
        start_text, dash, end_text = clock.partition("-")
        if not dash:
            raise ValueError("Preferred window must contain 'HH:MM-HH:MM'")
        start_text = start_text.strip()
        end_text = end_text.strip()
        if not _CLOCK.fullmatch(start_text) or not _CLOCK.fullmatch(end_text):
            raise ValueError("Preferred window times must use 'HH:MM' format")
        days = None
        if separator:
            days = _normalise_days(suffix)
        return {"start": start_text, "end": end_text, "days": days}

    @field_validator("days", mode="before")
    @classmethod
    def _validate_days(cls, value: Any) -> list[str] | None:
        return _normalise_days(value)


class PreferenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    language: str = "fr"
    tone: str = "neutral"
    timezone: str = "UTC"
    preferred_windows: list[PreferredWindow] = Field(default_factory=list)
    formats: list[str] = Field(default_factory=list)
    quiet_hours: dict = Field(default_factory=dict)
    weekly_availability: dict[str, list[str]] = Field(default_factory=dict)
    min_session_min: int = Field(default=15, ge=5)
    max_session_min: int = Field(default=60, le=480)
    break_after_min: int = Field(default=0, ge=0, le=240)
    break_duration_min: int = Field(default=10, ge=5, le=60)
    weekly_goal_minutes: int = Field(default=300, ge=30, le=10080)
    reminders_enabled: bool = True
    motivation_opt_in: bool = True
    motivation_frequency_per_week: int = Field(default=2, ge=0, le=21)

    @field_validator("weekly_availability", mode="before")
    @classmethod
    def _availability(cls, value: Any) -> dict[str, list[str]]:
        return _normalise_weekly_availability(value)


class PreferenceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str | None = None
    tone: str | None = None
    timezone: str | None = None
    preferred_windows: list[PreferredWindow] | None = None
    formats: list[str] | None = None
    quiet_hours: dict | None = None
    weekly_availability: dict[str, list[str]] | None = None
    min_session_min: int | None = Field(default=None, ge=5)
    max_session_min: int | None = Field(default=None, le=480)
    break_after_min: int | None = Field(default=None, ge=0, le=240)
    break_duration_min: int | None = Field(default=None, ge=5, le=60)
    weekly_goal_minutes: int | None = Field(default=None, ge=30, le=10080)
    reminders_enabled: bool | None = None
    motivation_opt_in: bool | None = None
    motivation_frequency_per_week: int | None = Field(default=None, ge=0, le=21)

    @field_validator("weekly_availability", mode="before")
    @classmethod
    def _availability(cls, value: Any) -> dict[str, list[str]] | None:
        if value is None:
            return None
        return _normalise_weekly_availability(value)


__all__ = ["PreferenceInput", "PreferenceUpdate", "PreferredWindow"]
