from datetime import date, datetime, timedelta

from .conftest import API

from .test_complaint_lifecycle import (
    update_officer_status,
)


def complaint_creation_date(
    complaint,
) -> date:

    timestamp = complaint["created_at"]

    return datetime.fromisoformat(
        timestamp.replace("Z", "+00:00")
    ).date()


def test_overview_reflects_persisted_complaints(
    client,
    actors,
    assigned_complaint,
):

    complaint_id = assigned_complaint["id"]

    update_officer_status(
        client,
        actors,
        complaint_id,
        "in_progress",
    )

    update_officer_status(
        client,
        actors,
        complaint_id,
        "resolved",
    )

    day = complaint_creation_date(
        assigned_complaint
    ).isoformat()

    response = client.get(
        f"{API}/admin/analytics/overview",

        headers=actors["admin"].headers,

        params={
            "start_date": day,
            "end_date": day,
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    data = response.json()

    assert data["total_complaints"] == 1

    assert data["completed_complaints"] == 1

    assert data["resolved_complaints"] == 1

    assert data["active_complaints"] == 0

    assert data["completion_rate"] == 100.0

    assert data["resolution_sample_count"] == 1

    assert data["average_resolution_hours"] >= 0

    categories = {
        item["name"]: item["count"]

        for item in data["by_category"]
    }

    assert categories["pothole"] == 1

    assert categories["garbage"] == 0


def test_department_statistics_match_actual_assignment(
    client,
    actors,
    assigned_complaint,
):

    day = complaint_creation_date(
        assigned_complaint
    ).isoformat()

    response = client.get(
        f"{API}/admin/analytics/departments",

        headers=actors["admin"].headers,

        params={
            "start_date": day,
            "end_date": day,
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    departments = response.json()["departments"]

    assert len(departments) == 1

    department = departments[0]

    assert department["department_name"] == (
        "Road Maintenance"
    )

    assert department["total_complaints"] == 1

    assert department["active_complaints"] == 1

    assert department["completed_complaints"] == 0


def test_daily_trends_include_zero_count_periods(
    client,
    actors,
    registered_complaint,
):

    creation_date = complaint_creation_date(
        registered_complaint
    )

    start = creation_date - timedelta(days=2)

    response = client.get(
        f"{API}/admin/analytics/trends",

        headers=actors["admin"].headers,

        params={
            "start_date": start.isoformat(),
            "end_date": creation_date.isoformat(),
            "granularity": "daily",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    data = response.json()

    assert data["total_complaints"] == 1

    assert [
        point["count"]
        for point in data["points"]
    ] == [0, 0, 1]


def test_date_filter_excludes_outside_complaints(
    client,
    actors,
    registered_complaint,
):

    previous_day = (
        complaint_creation_date(
            registered_complaint
        ) - timedelta(days=1)
    ).isoformat()

    response = client.get(
        f"{API}/admin/analytics/overview",

        headers=actors["admin"].headers,

        params={
            "start_date": previous_day,
            "end_date": previous_day,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_complaints"] == 0

    assert data["resolution_sample_count"] == 0

    assert data["average_resolution_hours"] is None