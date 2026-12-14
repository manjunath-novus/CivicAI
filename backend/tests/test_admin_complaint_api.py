"""HTTP integration tests for administrator complaint APIs."""

import pytest

from backend.app.core.security import hash_password

from backend.app.models import Department, User

# Reuse fixtures from the citizen complaint API tests.

from backend.tests.test_citizen_complaint_api import (
    auth_headers,
    citizen_headers,
    other_citizen_headers,
    officer_headers,
    complaint_payload,
    created_complaint
)


# ==========================================
# API CONFIGURATION
# ==========================================


BASE_URL = "/api/v1/admin/complaints"

CITIZEN_URL = "/api/v1/complaints"


# ==========================================
# ADMINISTRATOR AUTHENTICATION FIXTURE
# ==========================================


@pytest.fixture
def admin_headers(admin_token):

    return auth_headers(admin_token)


# ==========================================
# MUNICIPAL OFFICER TEST DATA
# ==========================================


@pytest.fixture
def staff_ids(test_session_factory):

    """Create eligible and ineligible municipal officers."""

    with test_session_factory() as db:

        electrical = Department(
            name="Electrical",
            description="Streetlight maintenance",
            is_active=True
        )

        db.add(electrical)
        db.flush()

        password_hash = hash_password(
            "AdminApiOfficer#2026"
        )

        eligible = User(
            name="Eligible Road Officer",
            email="admin_api_road@example.com",
            phone="9876541001",
            password_hash=password_hash,
            role="officer",
            department_id=1,
            is_active=True
        )

        wrong_department = User(
            name="Electrical Officer",
            email="admin_api_electrical@example.com",
            phone="9876541002",
            password_hash=password_hash,
            role="officer",
            department_id=electrical.id,
            is_active=True
        )

        inactive = User(
            name="Inactive Road Officer",
            email="admin_api_inactive@example.com",
            phone="9876541003",
            password_hash=password_hash,
            role="officer",
            department_id=1,
            is_active=False
        )

        db.add_all([
            eligible,
            wrong_department,
            inactive
        ])

        db.commit()

        return {
            "eligible": eligible.id,
            "wrong_department": wrong_department.id,
            "inactive": inactive.id
        }


# ==========================================
# REQUEST HELPERS
# ==========================================


def assign_officer(
    client,
    complaint_id,
    officer_id,
    headers
):

    return client.patch(
        f"{BASE_URL}/{complaint_id}/assign",
        json={
            "officer_id": officer_id,
            "remarks": "Assigned for investigation."
        },
        headers=headers
    )


def change_status(
    client,
    complaint_id,
    status,
    headers
):

    return client.patch(
        f"{BASE_URL}/{complaint_id}/status",
        json={
            "status": status,
            "remarks": "Administrative lifecycle operation."
        },
        headers=headers
    )


# ==========================================
# PROTECTED ENDPOINT CONFIGURATION
# ==========================================


PROTECTED_ENDPOINTS = [
    ("GET", "", None),

    ("GET", "/1", None),

    ("GET", "/1/history", None),

    (
        "PATCH",
        "/1/assign",
        {"officer_id": 2}
    ),

    (
        "PATCH",
        "/1/priority",
        {"priority": "high"}
    ),

    (
        "PATCH",
        "/1/status",
        {
            "status": "rejected",
            "remarks": "Administrative rejection test."
        }
    )
]


# ==========================================
# AUTHENTICATION AND AUTHORIZATION TESTS
# ==========================================


# Tests 1-18

@pytest.mark.parametrize(
    "method,path,payload",
    PROTECTED_ENDPOINTS
)
@pytest.mark.parametrize(
    "actor,expected_status",
    [
        ("anonymous", 401),
        ("citizen", 403),
        ("officer", 403)
    ]
)
def test_admin_endpoint_access_restricted(
    auth_client,
    request,
    method,
    path,
    payload,
    actor,
    expected_status
):

    if actor == "anonymous":

        headers = {}

    else:

        headers = request.getfixturevalue(
            f"{actor}_headers"
        )

    response = auth_client.request(
        method,
        f"{BASE_URL}{path}",
        json=payload,
        headers=headers
    )

    assert response.status_code == expected_status


# ==========================================
# ADMINISTRATOR LISTING TESTS
# ==========================================


# Test 19

def test_admin_list_all_complaints(
    auth_client,
    admin_headers,
    other_citizen_headers,
    complaint_payload,
    created_complaint
):

    # Register another complaint owned by a second citizen.

    response = auth_client.post(
        CITIZEN_URL,
        json=complaint_payload,
        headers=other_citizen_headers
    )

    assert response.status_code == 201

    second_id = response.json()["id"]

    # Administrators can view both citizens' complaints.

    response = auth_client.get(
        BASE_URL,
        headers=admin_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 2

    assert {
        item["id"] for item in result["items"]
    } == {
        created_complaint["id"],
        second_id
    }

    # Verify filtering and pagination.

    response = auth_client.get(
        BASE_URL,
        params={
            "category": "pothole",
            "status": "pending",
            "search": "POTHOLE",
            "skip": 0,
            "limit": 1
        },
        headers=admin_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 2
    assert len(result["items"]) == 1
    assert result["items"][0]["id"] == second_id

    # Nonmatching filter.

    response = auth_client.get(
        BASE_URL,
        params={"status": "resolved"},
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


# ==========================================
# COMPLAINT DETAILS AND HISTORY TESTS
# ==========================================


# Test 20

def test_admin_get_complaint_and_history(
    auth_client,
    admin_headers,
    created_complaint
):

    complaint_id = created_complaint["id"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["id"] == complaint_id

    assert result["reference_id"] == (
        created_complaint["reference_id"]
    )

    assert "password_hash" not in result

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 1
    assert history[0]["previous_status"] is None
    assert history[0]["new_status"] == "pending"


# Test 21

def test_admin_missing_complaint(
    auth_client,
    admin_headers
):

    response = auth_client.get(
        f"{BASE_URL}/999999",
        headers=admin_headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{BASE_URL}/999999/history",
        headers=admin_headers
    )

    assert response.status_code == 404

    response = auth_client.patch(
        f"{BASE_URL}/999999/priority",
        json={"priority": "high"},
        headers=admin_headers
    )

    assert response.status_code == 404


# ==========================================
# OFFICER ASSIGNMENT TESTS
# ==========================================


# Test 22

def test_admin_assign_eligible_officer(
    auth_client,
    admin_headers,
    created_complaint,
    staff_ids
):

    complaint_id = created_complaint["id"]

    response = assign_officer(
        auth_client,
        complaint_id,
        staff_ids["eligible"],
        admin_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "assigned"
    assert result["officer_id"] == staff_ids["eligible"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 2
    assert history[-1]["previous_status"] == "pending"
    assert history[-1]["new_status"] == "assigned"


# Test 23

def test_admin_wrong_department_officer_rejected(
    auth_client,
    admin_headers,
    created_complaint,
    staff_ids
):

    complaint_id = created_complaint["id"]

    response = assign_officer(
        auth_client,
        complaint_id,
        staff_ids["wrong_department"],
        admin_headers
    )

    assert response.status_code == 409

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    assert response.json()["officer_id"] is None


# Test 24

def test_admin_inactive_officer_rejected(
    auth_client,
    admin_headers,
    created_complaint,
    staff_ids
):

    response = assign_officer(
        auth_client,
        created_complaint["id"],
        staff_ids["inactive"],
        admin_headers
    )

    assert response.status_code == 409


# Test 25

def test_admin_non_officer_assignment_rejected(
    auth_client,
    admin_headers,
    created_complaint
):

    response = assign_officer(
        auth_client,
        created_complaint["id"],
        created_complaint["citizen_id"],
        admin_headers
    )

    assert response.status_code == 409

    # A nonexistent officer must also be rejected.

    response = assign_officer(
        auth_client,
        created_complaint["id"],
        999999,
        admin_headers
    )

    assert response.status_code == 404


# Test 26

def test_admin_duplicate_assignment_rejected(
    auth_client,
    admin_headers,
    created_complaint,
    staff_ids
):

    complaint_id = created_complaint["id"]

    first = assign_officer(
        auth_client,
        complaint_id,
        staff_ids["eligible"],
        admin_headers
    )

    assert first.status_code == 200

    second = assign_officer(
        auth_client,
        complaint_id,
        staff_ids["eligible"],
        admin_headers
    )

    assert second.status_code == 409

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    # Failed duplicate assignment must not create history.

    assert len(response.json()) == 2


# ==========================================
# PRIORITY MANAGEMENT TESTS
# ==========================================


# Test 27

def test_admin_update_complaint_priority(
    auth_client,
    admin_headers,
    citizen_headers,
    created_complaint
):

    complaint_id = created_complaint["id"]

    for priority in [
        "low",
        "medium",
        "high",
        "critical"
    ]:

        response = auth_client.patch(
            f"{BASE_URL}/{complaint_id}/priority",
            json={"priority": priority},
            headers=admin_headers
        )

        assert response.status_code == 200
        assert response.json()["priority"] == priority

    # Citizen must see the persisted priority change.

    response = auth_client.get(
        f"{CITIZEN_URL}/{complaint_id}",
        headers=citizen_headers
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "critical"


# ==========================================
# REJECTION AND TERMINAL STATUS TESTS
# ==========================================


# Test 28

def test_admin_reject_complaint(
    auth_client,
    admin_headers,
    created_complaint
):

    complaint_id = created_complaint["id"]

    response = change_status(
        auth_client,
        complaint_id,
        "rejected",
        admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["resolved_at"] is None

    # Rejected complaints cannot be modified.

    response = auth_client.patch(
        f"{BASE_URL}/{complaint_id}/priority",
        json={"priority": "high"},
        headers=admin_headers
    )

    assert response.status_code == 409

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        admin_headers
    )

    assert response.status_code == 409

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 2
    assert history[-1]["new_status"] == "rejected"


# ==========================================
# ADMINISTRATIVE LIFECYCLE TESTS
# ==========================================


# Test 29

def test_admin_complaint_lifecycle(
    auth_client,
    admin_headers,
    created_complaint,
    staff_ids
):

    complaint_id = created_complaint["id"]

    # Pending cannot move directly to resolved.

    response = change_status(
        auth_client,
        complaint_id,
        "resolved",
        admin_headers
    )

    assert response.status_code == 409

    # Assignment requires its dedicated endpoint.

    response = change_status(
        auth_client,
        complaint_id,
        "assigned",
        admin_headers
    )

    assert response.status_code == 409

    # Perform a valid assignment.

    response = assign_officer(
        auth_client,
        complaint_id,
        staff_ids["eligible"],
        admin_headers
    )

    assert response.status_code == 200

    # Begin investigation.

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"

    # Resolve complaint.

    response = change_status(
        auth_client,
        complaint_id,
        "resolved",
        admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert response.json()["resolved_at"] is not None

    # Administrators cannot close the complaint.

    response = change_status(
        auth_client,
        complaint_id,
        "closed",
        admin_headers
    )

    assert response.status_code == 403

    # Administrators can reopen resolved complaints.

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        admin_headers
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["resolved_at"] is None

    # Verify complete lifecycle history.

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    assert [
        event["new_status"]
        for event in response.json()
    ] == [
        "pending",
        "assigned",
        "in_progress",
        "resolved",
        "in_progress"
    ]


# ==========================================
# REQUEST VALIDATION TESTS
# ==========================================


# Test 30

def test_admin_invalid_request_validation(
    auth_client,
    admin_headers,
    created_complaint
):

    complaint_id = created_complaint["id"]

    invalid_requests = [

        (
            f"{BASE_URL}/{complaint_id}/assign",
            {"officer_id": 0}
        ),

        (
            f"{BASE_URL}/{complaint_id}/priority",
            {"priority": "invalid"}
        ),

        (
            f"{BASE_URL}/{complaint_id}/status",
            {
                "status": "invalid",
                "remarks": "Invalid status request."
            }
        ),

        (
            f"{BASE_URL}/{complaint_id}/status",
            {"status": "rejected"}
        ),

        (
            f"{BASE_URL}/{complaint_id}/assign",
            {
                "officer_id": 1,
                "department_id": 99
            }
        )
    ]

    for path, payload in invalid_requests:

        response = auth_client.patch(
            path,
            json=payload,
            headers=admin_headers
        )

        assert response.status_code == 422

    # Invalid complaint identifier.

    response = auth_client.get(
        f"{BASE_URL}/0",
        headers=admin_headers
    )

    assert response.status_code == 422

    # Invalid pagination.

    response = auth_client.get(
        BASE_URL,
        params={"limit": 101},
        headers=admin_headers
    )

    assert response.status_code == 422