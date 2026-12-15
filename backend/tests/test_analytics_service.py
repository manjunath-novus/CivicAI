from datetime import date
from unittest.mock import MagicMock

import pytest

from backend.app.schemas.analytics import (
    AnalyticsDateRange,
)

from backend.app.services.analytics_service import (
    AnalyticsService,
    completion_rate,
    round_duration,
    build_distribution,
)


@pytest.fixture
def date_range():

    return AnalyticsDateRange(
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 5),
    )


@pytest.fixture
def repository():

    repository = MagicMock()

    repository.overview.return_value = {
        "total": 5,
        "active": 2,
        "completed": 2,
        "average_resolution_hours": 36.0,
        "resolution_sample_count": 2,
    }

    distributions = {
        "status": {
            "pending": 1,
            "in_progress": 1,
            "resolved": 1,
            "closed": 1,
            "rejected": 1,
        },

        "category": {
            "pothole": 2,
            "water_supply": 2,
            "other": 1,
        },

        "priority": {
            "medium": 3,
            "high": 1,
            "low": 1,
        },
    }

    repository.distribution.side_effect = (
        lambda field, _range:
        distributions[field]
    )

    repository.department_statistics.return_value = [
        {
            "department_id": 1,
            "department_name": "Road Maintenance",
            "total": 2,
            "active": 1,
            "completed": 1,
            "rejected": 0,
            "average_resolution_hours": 24.0,
            "resolution_sample_count": 1,
        },
        {
            "department_id": None,
            "department_name": None,
            "total": 1,
            "active": 0,
            "completed": 0,
            "rejected": 1,
            "average_resolution_hours": None,
            "resolution_sample_count": 0,
        },
    ]

    repository.daily_registration_counts.return_value = {
        "2026-12-01": 2,
        "2026-12-02": 1,
        "2026-12-03": 1,
        "2026-12-05": 1,
    }

    return repository


def test_calculates_completion_rate():

    assert completion_rate(2, 5) == 40.0

    assert completion_rate(1, 3) == 33.33


def test_handles_zero_complaints():

    assert completion_rate(0, 0) == 0.0


def test_preserves_missing_resolution_duration():

    assert round_duration(None) is None

    assert round_duration(12.3456) == 12.35


def test_zero_fills_distributions():

    result = build_distribution(
        ("pending", "resolved"),
        {"resolved": 2},
    )

    assert [
        (item.name, item.count)
        for item in result
    ] == [
        ("pending", 0),
        ("resolved", 2),
    ]


def test_preserves_additional_distribution_values():

    result = build_distribution(
        ("pending",),
        {
            "pending": 1,
            "future_status": 2,
        },
    )

    assert [
        item.name
        for item in result
    ] == [
        "pending",
        "future_status",
    ]


def test_builds_overview_metrics(
    repository,
    date_range,
):

    service = AnalyticsService(
        repository
    )

    result = service.get_overview(
        date_range
    )

    assert result.total_complaints == 5

    assert result.active_complaints == 2

    assert result.completed_complaints == 2

    assert result.completion_rate == 40.0

    assert result.assigned_complaints == 0

    assert result.average_resolution_hours == 36.0

    assert len(result.by_status) == 6

    assert len(result.by_category) == 8

    assert len(result.by_priority) == 4


def test_builds_department_metrics(
    repository,
    date_range,
):

    service = AnalyticsService(
        repository
    )

    result = (
        service.get_department_analytics(
            date_range
        )
    )

    assert len(result.departments) == 2

    assert result.departments[0].completion_rate == 50.0

    assert result.departments[1].department_name == (
        "Unassigned department"
    )

    assert (
        result.departments[1]
        .average_resolution_hours
        is None
    )


def test_zero_fills_daily_trends(
    repository,
    date_range,
):

    service = AnalyticsService(
        repository
    )

    result = service.get_trends(
        date_range,
        "daily",
    )

    assert [
        point.count
        for point in result.points
    ] == [2, 1, 1, 0, 1]

    assert result.total_complaints == 5


def test_builds_monthly_trends(
    repository,
):

    repository.daily_registration_counts.return_value = {
        "2026-10-31": 2,
        "2026-12-01": 3,
    }

    date_range = AnalyticsDateRange(
        start_date=date(2026, 10, 1),
        end_date=date(2026, 12, 15),
    )

    service = AnalyticsService(
        repository
    )

    result = service.get_trends(
        date_range,
        "monthly",
    )

    assert [
        (point.period, point.count)
        for point in result.points
    ] == [
        ("2026-10", 2),
        ("2026-11", 0),
        ("2026-12", 3),
    ]

    assert result.total_complaints == 5


def test_handles_empty_daily_trends(
    repository,
    date_range,
):

    repository.daily_registration_counts.return_value = {}

    service = AnalyticsService(
        repository
    )

    result = service.get_trends(
        date_range
    )

    assert result.total_complaints == 0

    assert len(result.points) == 5

    assert all(
        point.count == 0
        for point in result.points
    )


def test_rejects_invalid_granularity(
    repository,
    date_range,
):

    service = AnalyticsService(
        repository
    )

    with pytest.raises(ValueError):

        service.get_trends(
            date_range,
            "weekly",
        )