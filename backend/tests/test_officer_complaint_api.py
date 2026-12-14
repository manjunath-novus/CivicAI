"""HTTP integration tests for municipal officer complaint APIs."""

import pytest

from backend.app.core.security import hash_password

from backend.app.models import Department, User

from backend.app.repositories import DepartmentRepository


# ==========================================
# API CONFIGURATION
# ==========================================


BASE_URL = "/api/v1/officers/complaints"

ADMIN_URL = "/api/v1/admin/complaints"

CITIZEN_URL = "/api/v1/complaints"


def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# AUTHENTICATION FIXTURES
# ==========================================


@pytest.fixture
def citizen_headers(citizen_token):
    return auth_headers(citizen_token)


@pytest.fixture
def admin_headers(admin_token):
    return auth_headers(admin_token)


# ==========================================
# COMPLAINT REQUEST FIXTURE
# ==========================================


@pytest.fixture
def complaint_payload():
    return {
        "title": "Large pothole on main road",
        "description": (
            "A large pothole is causing problems "
            "for vehicles and pedestrians."
        ),
        "category": "pothole",
        "address": "Fictional Main Road, Bengaluru",
        "latitude": 12.9716,
        "longitude": 77.5946
    }


# ==========================================
# MUNICIPAL OFFICER FIXTURE
# ==========================================


@pytest.fixture
def officer_accounts(
    auth_client,
    test_session_factory
):

    password = "OfficerApiTest#2026"

    with test_session_factory() as db:

        departments = DepartmentRepository(db)

        road = departments.get_by_name(
            "Road Maintenance"
        )

        assert road is not None

        electrical = departments.get_by_name(
            "Electrical"
        )

        if electrical is None:

            electrical = Department(
                name="Electrical",
                description="Streetlight maintenance",
                is_active=True
            )

            db.add(electrical)
            db.flush()

        password_hash = hash_password(password)

        officer = User(
            name="Primary Road Officer",
            email="primary_officer@example.com",
            phone="9876542001",
            password_hash=password_hash,
            role="officer",
            department_id=road.id,
            is_active=True
        )

        other_officer = User(
            name="Secondary Road Officer",
            email="secondary_officer@example.com",
            phone="9876542002",
            password_hash=password_hash,
            role="officer",
            department_id=road.id,
            is_active=True
        )

        db.add_all([
            officer,
            other_officer
        ])

        db.commit()

        accounts = {
            "officer_id": officer.id,
            "other_officer_id": other_officer.id,
            "road_id": road.id,
            "electrical_id": electrical.id
        }

    for key, email in [
        (
            "officer_headers",
            "primary_officer@example.com"
        ),
        (
            "other_officer_headers",
            "secondary_officer@example.com"
        )
    ]:

        response = auth_client.post(
            "/api/v1/auth/login",
            data={
                "username": email,
                "password": password
            }
        )

        assert response.status_code == 200, (
            response.text
        )

        accounts[key] = auth_headers(
            response.json()["access_token"]
        )

    return accounts


# ==========================================
# REQUEST HELPERS
# ==========================================


def create_complaint(
    client,
    payload,
    headers
):

    response = client.post(
        CITIZEN_URL,
        json=payload,
        headers=headers
    )

    assert response.status_code == 201, response.text

    return response.json()


def assign_complaint(
    client,
    complaint_id,
    officer_id,
    headers
):

    response = client.patch(
        f"{ADMIN_URL}/{complaint_id}/assign",
        json={
            "officer_id": officer_id,
            "remarks": "Assigned for investigation."
        },
        headers=headers
    )

    assert response.status_code == 200, response.text

    return response.json()


def change_status(
    client,
    complaint_id,
    new_status,
    headers
):

    return client.patch(
        f"{BASE_URL}/{complaint_id}/status",
        json={
            "status": new_status,
            "remarks": "Officer lifecycle operation."
        },
        headers=headers
    )


# ==========================================
# ASSIGNED COMPLAINT SCENARIO
# ==========================================


@pytest.fixture
def officer_scenario(
    auth_client,
    citizen_headers,
    admin_headers,
    complaint_payload,
    officer_accounts
):

    # Complaint assigned to the primary officer.

    own = create_complaint(
        auth_client,
        complaint_payload,
        citizen_headers
    )

    assign_complaint(
        auth_client,
        own["id"],
        officer_accounts["officer_id"],
        admin_headers
    )

    # Complaint assigned to another officer
    # from the same department.

    other = create_complaint(
        auth_client,
        complaint_payload,
        citizen_headers
    )

    assign_complaint(
        auth_client,
        other["id"],
        officer_accounts["other_officer_id"],
        admin_headers
    )

    # Pending complaint without any assigned officer.

    pending = create_complaint(
        auth_client,
        complaint_payload,
        citizen_headers
    )

    return {
        **officer_accounts,
        "own": own,
        "other": other,
        "pending": pending
    }


# ==========================================
# PROTECTED ENDPOINT CONFIGURATION
# ==========================================


PROTECTED_ENDPOINTS = [
    ("GET", "", None),

    ("GET", "/1", None),

    ("GET", "/1/history", None),

    (
        "PATCH",
        "/1/status",
        {
            "status": "in_progress",
            "remarks": "Investigation started."
        }
    )
]


# ==========================================
# AUTHENTICATION AND ROLE TESTS
# ==========================================


# Tests 1-12

@pytest.mark.parametrize(
    "method,path,payload",
    PROTECTED_ENDPOINTS
)
@pytest.mark.parametrize(
    "actor,expected_status",
    [
        ("anonymous", 401),
        ("citizen", 403),
        ("admin", 403)
    ]
)
def test_officer_endpoint_access_restricted(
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
# OFFICER LISTING TESTS
# ==========================================


# Test 13

def test_officer_list_assigned_complaints(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    response = auth_client.get(
        BASE_URL,
        headers=context["officer_headers"]
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 1
    assert len(result["items"]) == 1

    assert result["items"][0]["id"] == (
        context["own"]["id"]
    )

    assert result["items"][0]["officer_id"] == (
        context["officer_id"]
    )


# Test 14

def test_officer_filter_scope(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    response = auth_client.get(
        BASE_URL,
        params={
            "category": "pothole",
            "status": "assigned",
            "search": "POTHOLE"
        },
        headers=context["officer_headers"]
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1

    conflicting_filters = [
        {
            "officer_id": context["other_officer_id"]
        },
        {
            "department_id": context["electrical_id"]
        },
        {
            "status": "pending"
        }
    ]

    for filters in conflicting_filters:

        response = auth_client.get(
            BASE_URL,
            params=filters,
            headers=context["officer_headers"]
        )

        assert response.status_code == 200
        assert response.json()["total"] == 0
        assert response.json()["items"] == []

    response = auth_client.get(
        BASE_URL,
        params={"limit": 101},
        headers=context["officer_headers"]
    )

    assert response.status_code == 422


# Test 15

def test_officer_pagination(
    auth_client,
    officer_scenario,
    complaint_payload,
    citizen_headers,
    admin_headers
):

    context = officer_scenario

    second = create_complaint(
        auth_client,
        complaint_payload,
        citizen_headers
    )

    assign_complaint(
        auth_client,
        second["id"],
        context["officer_id"],
        admin_headers
    )

    first_page = auth_client.get(
        BASE_URL,
        params={"skip": 0, "limit": 1},
        headers=context["officer_headers"]
    )

    second_page = auth_client.get(
        BASE_URL,
        params={"skip": 1, "limit": 1},
        headers=context["officer_headers"]
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200

    assert first_page.json()["total"] == 2
    assert second_page.json()["total"] == 2

    assert len(first_page.json()["items"]) == 1
    assert len(second_page.json()["items"]) == 1

    assert first_page.json()["items"][0]["id"] == (
        second["id"]
    )

    assert second_page.json()["items"][0]["id"] == (
        context["own"]["id"]
    )


# ==========================================
# COMPLAINT RETRIEVAL TESTS
# ==========================================


# Test 16

def test_officer_get_assigned_complaint(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=context["officer_headers"]
    )

    assert response.status_code == 200

    result = response.json()

    assert result["id"] == complaint_id

    assert result["status"] == "assigned"

    assert result["officer_id"] == (
        context["officer_id"]
    )

    assert "password_hash" not in result


# Test 17

def test_officer_get_complaint_history(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=context["officer_headers"]
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 2

    assert [
        event["new_status"]
        for event in history
    ] == [
        "pending",
        "assigned"
    ]


# Test 18

def test_officer_missing_complaint(
    auth_client,
    officer_accounts
):

    headers = officer_accounts["officer_headers"]

    response = auth_client.get(
        f"{BASE_URL}/999999",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{BASE_URL}/999999/history",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{BASE_URL}/0",
        headers=headers
    )

    assert response.status_code == 422


# ==========================================
# RESOURCE AUTHORIZATION TESTS
# ==========================================


# Tests 19-21

@pytest.mark.parametrize(
    "operation",
    [
        "details",
        "history",
        "status"
    ]
)
def test_other_officer_complaint_access_denied(
    auth_client,
    officer_scenario,
    operation
):

    context = officer_scenario

    complaint_id = context["other"]["id"]

    headers = context["officer_headers"]

    if operation == "details":

        response = auth_client.get(
            f"{BASE_URL}/{complaint_id}",
            headers=headers
        )

    elif operation == "history":

        response = auth_client.get(
            f"{BASE_URL}/{complaint_id}/history",
            headers=headers
        )

    else:

        response = change_status(
            auth_client,
            complaint_id,
            "in_progress",
            headers
        )

    assert response.status_code == 404


# Test 22

def test_officer_unassigned_complaint_denied(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["pending"]["id"]

    headers = context["officer_headers"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 404

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 404


# ==========================================
# VALID LIFECYCLE TESTS
# ==========================================


# Test 23

def test_officer_start_investigation(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "in_progress"
    assert response.json()["resolved_at"] is None

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 3

    assert history[-1]["previous_status"] == "assigned"

    assert history[-1]["new_status"] == "in_progress"

    assert history[-1]["changed_by_id"] == (
        context["officer_id"]
    )


# Test 24

def test_officer_resolve_complaint(
    auth_client,
    officer_scenario,
    citizen_headers
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 200

    response = change_status(
        auth_client,
        complaint_id,
        "resolved",
        headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "resolved"

    assert response.json()["resolved_at"] is not None

    # Verify that the citizen can see the resolution.

    response = auth_client.get(
        f"{CITIZEN_URL}/{complaint_id}",
        headers=citizen_headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "resolved"

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 200

    assert [
        event["new_status"]
        for event in response.json()
    ] == [
        "pending",
        "assigned",
        "in_progress",
        "resolved"
    ]


# ==========================================
# INVALID LIFECYCLE TESTS
# ==========================================


# Test 25

def test_officer_direct_resolution_rejected(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = change_status(
        auth_client,
        complaint_id,
        "resolved",
        headers
    )

    assert response.status_code == 409

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "assigned"


# Tests 26-28

@pytest.mark.parametrize(
    "forbidden_status",
    [
        "rejected",
        "closed",
        "pending"
    ]
)
def test_officer_forbidden_status_operations(
    auth_client,
    officer_scenario,
    forbidden_status
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = change_status(
        auth_client,
        complaint_id,
        forbidden_status,
        headers
    )

    assert response.status_code == 403

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "assigned"

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# Test 29

def test_officer_cannot_reopen_resolved_complaint(
    auth_client,
    officer_scenario
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 200

    response = change_status(
        auth_client,
        complaint_id,
        "resolved",
        headers
    )

    assert response.status_code == 200

    resolution_timestamp = response.json()["resolved_at"]

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 403

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "resolved"

    assert response.json()["resolved_at"] == (
        resolution_timestamp
    )

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 200

    assert len(response.json()) == 4


# ==========================================
# DEPARTMENT AUTHORIZATION TEST
# ==========================================


# Test 30

def test_officer_department_transfer_revokes_access(
    auth_client,
    officer_scenario,
    test_session_factory
):

    context = officer_scenario

    complaint_id = context["own"]["id"]

    headers = context["officer_headers"]

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 200

    # Simulate a persisted officer department transfer.

    with test_session_factory() as db:

        officer = db.get(
            User,
            context["officer_id"]
        )

        assert officer is not None

        officer.department_id = (
            context["electrical_id"]
        )

        db.commit()

    # Existing JWT must not bypass the new department scope.

    response = auth_client.get(
        BASE_URL,
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total"] == 0
    assert response.json()["items"] == []

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{BASE_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 404

    response = change_status(
        auth_client,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 404