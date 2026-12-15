from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.app.api.v1 import analytics

from backend.app.services.analytics_service import (
    AnalyticsService,
)


BASE_URL = "/api/v1/admin/analytics"

DATE_QUERY = (
    "?start_date=2026-12-01"
    "&end_date=2026-12-05"
)


@pytest.fixture
def analytics_context():

    actor = SimpleNamespace(
        id=1,
        role="admin",
        is_active=True,
    )

    repository = MagicMock()

    repository.overview.return_value = {
        "total": 0,
        "active": 0,
        "completed": 0,
        "average_resolution_hours": None,
        "resolution_sample_count": 0,
    }

    repository.distribution.return_value = {}

    repository.department_statistics.return_value = []

    repository.daily_registration_counts.return_value = {}

    service = AnalyticsService(
        repository
    )

    app = FastAPI()

    app.include_router(
        analytics.router,
        prefix="/api/v1",
    )

    app.dependency_overrides[
        analytics.get_current_user
    ] = lambda: actor

    app.dependency_overrides[
        analytics.provide_analytics_service
    ] = lambda: service

    with TestClient(app) as client:

        yield SimpleNamespace(
            client=client,
            actor=actor,
            repository=repository,
            app=app,
        )


def test_admin_can_access_overview(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/overview{DATE_QUERY}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_complaints"] == 0

    assert data["completion_rate"] == 0.0

    assert data[
        "average_resolution_hours"
    ] is None

    assert data["date_range"] == {
        "start_date": "2026-12-01",
        "end_date": "2026-12-05",
    }


def test_admin_can_access_department_analytics(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/departments{DATE_QUERY}"
    )

    assert response.status_code == 200

    assert response.json()["departments"] == []


def test_admin_can_access_daily_trends(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/trends{DATE_QUERY}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["granularity"] == "daily"

    assert len(data["points"]) == 5

    assert data["total_complaints"] == 0


def test_admin_can_access_monthly_trends(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/trends"
        "?start_date=2026-10-01"
        "&end_date=2026-12-05"
        "&granularity=monthly"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["granularity"] == "monthly"

    assert len(data["points"]) == 3


@pytest.mark.parametrize(
    "role",
    ["citizen", "officer"],
)
@pytest.mark.parametrize(
    "endpoint",
    ["overview", "departments", "trends"],
)
def test_denies_non_admin_users(
    analytics_context,
    role,
    endpoint,
):

    analytics_context.actor.role = role

    response = analytics_context.client.get(
        f"{BASE_URL}/{endpoint}{DATE_QUERY}"
    )

    assert response.status_code == 403

    analytics_context.repository.overview.assert_not_called()

    analytics_context.repository.department_statistics.assert_not_called()

    analytics_context.repository.daily_registration_counts.assert_not_called()


def test_denies_inactive_admin(
    analytics_context,
):

    analytics_context.actor.is_active = False

    response = analytics_context.client.get(
        f"{BASE_URL}/overview"
    )

    assert response.status_code == 403


def test_denies_unauthenticated_user(
    analytics_context,
):

    def reject_authentication():

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    analytics_context.app.dependency_overrides[
        analytics.get_current_user
    ] = reject_authentication

    response = analytics_context.client.get(
        f"{BASE_URL}/overview"
    )

    assert response.status_code == 401

    analytics_context.repository.overview.assert_not_called()


@pytest.mark.parametrize(
    "query",
    [
        "?start_date=2026-12-01",

        "?start_date=2026-12-15"
        "&end_date=2026-12-01",

        "?start_date=2025-01-01"
        "&end_date=2026-12-31",

        "?start_date=invalid"
        "&end_date=2026-12-01",
    ],
)
def test_rejects_invalid_date_ranges(
    analytics_context,
    query,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/overview{query}"
    )

    assert response.status_code == 422

    analytics_context.repository.overview.assert_not_called()


def test_rejects_invalid_trend_granularity(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/trends"
        "?granularity=weekly"
    )

    assert response.status_code == 422


def test_uses_default_reporting_period(
    analytics_context,
):

    response = analytics_context.client.get(
        f"{BASE_URL}/overview"
    )

    assert response.status_code == 200

    data = response.json()["date_range"]

    start = date.fromisoformat(
        data["start_date"]
    )

    end = date.fromisoformat(
        data["end_date"]
    )

    assert (end - start).days + 1 == 30