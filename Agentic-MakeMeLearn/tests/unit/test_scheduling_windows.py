from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.schemas.preference import PreferenceInput, PreferredWindow
from app.services.scheduling_service import (
    _in_quiet_hours,
    _local_date,
    _parse_window,
)

NEW_YORK = ZoneInfo("America/New_York")


def test_preferred_window_accepts_string_dict_and_typed_schema() -> None:
    from_string = PreferenceInput.model_validate(
        {"preferred_windows": ["09:00-12:00|mon,tue"]}
    ).preferred_windows
    from_dict = PreferenceInput.model_validate(
        {
            "preferred_windows": [
                {"start": "09:00", "end": "12:00", "days": ["mon"]}
            ]
        }
    ).preferred_windows
    from_schema = PreferenceInput(
        preferred_windows=[PreferredWindow(start="09:00", end="12:00")]
    ).preferred_windows

    assert from_string == [
        PreferredWindow(start="09:00", end="12:00", days=["mon", "tue"])
    ]
    assert from_dict == [PreferredWindow(start="09:00", end="12:00", days=["mon"])]
    assert from_schema == [PreferredWindow(start="09:00", end="12:00")]


def test_local_day_is_computed_in_user_timezone() -> None:
    instant = datetime(2026, 1, 5, 2, 0, tzinfo=timezone.utc)
    assert _local_date(instant, NEW_YORK) == date(2026, 1, 4)


def test_window_is_converted_from_local_time_to_utc() -> None:
    bounds = _parse_window("09:00-12:00", date(2026, 1, 5), NEW_YORK)
    assert bounds is not None
    start, end = bounds
    assert start == datetime(2026, 1, 5, 14, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 1, 5, 17, 0, tzinfo=timezone.utc)


def test_overnight_window_rolls_over_to_next_day() -> None:
    window = {"start": "23:00", "end": "01:00", "days": ["mon"]}
    bounds = _parse_window(window, date(2026, 1, 5), NEW_YORK)
    assert bounds is not None
    start, end = bounds
    assert start == datetime(2026, 1, 6, 4, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 1, 6, 6, 0, tzinfo=timezone.utc)


def test_window_days_filter_uses_local_weekday() -> None:
    assert _parse_window("09:00-12:00|tue", date(2026, 1, 5), NEW_YORK) is None
    assert _parse_window("09:00-12:00|mon", date(2026, 1, 5), NEW_YORK) is not None


@pytest.mark.parametrize(
    ("start_text", "end_text", "expected"),
    [
        ("22:30", "23:30", True),
        ("20:00", "21:00", False),
    ],
)
def test_quiet_hours_are_checked_in_user_timezone(
    start_text: str, end_text: str, expected: bool
) -> None:
    bounds = _parse_window(
        f"{start_text}-{end_text}", date(2026, 1, 5), NEW_YORK
    )
    assert bounds is not None
    start, end = bounds
    quiet_hours = {"start": "23:00", "end": "06:00"}
    assert _in_quiet_hours(start, end, quiet_hours, NEW_YORK) is expected
