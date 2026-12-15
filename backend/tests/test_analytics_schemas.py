from datetime import date, datetime, timezone

import pytest

from pydantic import ValidationError

from backend.app.schemas.analytics import (
    AnalyticsDateRange,
    default_date_range,
)


def test_accepts_valid_date_range():

    result = AnalyticsDateRange(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 15),
    )

    assert result.start_date == date(
        2026, 12, 1
    )


def test_accepts_single_day_range():

    result = AnalyticsDateRange(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
    )

    assert result.start_date == result.end_date


def test_rejects_reversed_date_range():

    with pytest.raises(ValidationError):

        AnalyticsDateRange(
            start_date=date(2026, 12, 15),
            end_date=date(2026, 12, 1),
        )


def test_rejects_excessive_date_range():

    with pytest.raises(ValidationError):

        AnalyticsDateRange(
            start_date=date(2025, 1, 1),
            end_date=date(2026, 12, 31),
        )


def test_accepts_maximum_366_days():

    result = AnalyticsDateRange(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31),
    )

    assert (
        result.end_date - result.start_date
    ).days + 1 == 366


def test_default_range_covers_30_days():

    result = default_date_range()

    today = datetime.now(
        timezone.utc
    ).date()

    assert result.end_date == today

    assert (
        result.end_date - result.start_date
    ).days + 1 == 30