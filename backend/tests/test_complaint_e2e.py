"""End-to-end integration tests for CivicAI complaint management."""

import pytest

from backend.app.core.security import hash_password

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    User
)

from backend.app.repositories import DepartmentRepository


# ==========================================
# API CONFIGURATION
# ==========================================


AUTH_URL = "/api/v1/auth"

CITIZEN_URL = "/api/v1/complaints"

ADMIN_URL = "/api/v1/admin/complaints"

OFFICER_URL = "/api/v1/officers/complaints"


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================


def auth_headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


def login(client, email, password):

    response = client.post(
        f"{AUTH_URL}/login",
        data={
            "username": email,
            "password": password
        }
    )

    assert response.status_code == 200, response.text

    return auth_headers(
        response.json()["access_token"]
    )


def register_citizen(client, name, email, phone):

    password = "E2ECitizen#2026"

    response = client.post(
        f"{AUTH_URL}/register",
        json={
            "name": name,
            "email": email,
            "phone": phone,
            "password": password
        }
    )

    assert response.status_code == 201, response.text

    return login(
        client,
        email,
        password
    )


# ==========================================
# USER ACCOUNT FIXTURE
# ==========================================


@pytest.fixture
def actors(
    auth_client,
    admin_token,
    test_session_factory
):

    citizen = register_citizen(
        auth_client,
        "E2E Primary Citizen",
        "e2e_citizen@example.com",
        "9876543001"
    )

    other_citizen = register_citizen(
        auth_client,
        "E2E Secondary Citizen",
        "e2e_other_citizen@example.com",
        "9876543002"
    )

    password = "E2EOfficer#2026"

    with test_session_factory() as db:

        repository = DepartmentRepository(db)

        department = repository.get_by_name(
            "Road Maintenance"
        )

        assert department is not None

        officer = User(
            name="E2E Primary Officer",
            email="e2e_officer@example.com",
            phone="9876543003",
            password_hash=hash_password(password),
            role="officer",
            department_id=department.id,
            is_active=True
        )

        other_officer = User(
            name="E2E Secondary Officer",
            email="e2e_other_officer@example.com",
            phone="9876543004",
            password_hash=hash_password(password),
            role="officer",
            department_id=department.id,
            is_active=True
        )

        db.add_all([
            officer,
            other_officer
        ])

        db.commit()

        officer_id = officer.id

        other_officer_id = other_officer.id

        department_id = department.id

    return {
        "citizen": citizen,

        "other_citizen": other_citizen,

        "admin": auth_headers(admin_token),

        "officer": login(
            auth_client,
            "e2e_officer@example.com",
            password
        ),

        "other_officer": login(
            auth_client,
            "e2e_other_officer@example.com",
            password
        ),

        "officer_id": officer_id,

        "other_officer_id": other_officer_id,

        "department_id": department_id
    }


# ==========================================
# COMPLAINT REQUEST HELPERS
# ==========================================


def create_complaint(client, headers):

    response = client.post(
        CITIZEN_URL,
        headers=headers,
        json={
            "title": "Large pothole on residential road",
            "description": (
                "A large pothole is causing serious "
                "inconvenience to vehicles and pedestrians."
            ),
            "category": "pothole",
            "address": "Fictional Residential Road, Bengaluru",
            "latitude": 12.9716,
            "longitude": 77.5946
        }
    )

    assert response.status_code == 201, response.text

    return response.json()


def assign_complaint(
    client,
    complaint_id,
    actors
):

    response = client.patch(
        f"{ADMIN_URL}/{complaint_id}/assign",
        headers=actors["admin"],
        json={
            "officer_id": actors["officer_id"],
            "remarks": "Assigned for investigation."
        }
    )

    assert response.status_code == 200, response.text

    return response.json()


def change_status(
    client,
    base_url,
    complaint_id,
    status,
    headers
):

    return client.patch(
        f"{base_url}/{complaint_id}/status",
        headers=headers,
        json={
            "status": status,
            "remarks": "Automated lifecycle verification."
        }
    )


def get_history(
    client,
    complaint_id,
    actors
):

    response = client.get(
        f"{ADMIN_URL}/{complaint_id}/history",
        headers=actors["admin"]
    )

    assert response.status_code == 200, response.text

    return response.json()


def resolve_complaint(
    client,
    complaint_id,
    actors
):

    response = change_status(
        client,
        OFFICER_URL,
        complaint_id,
        "in_progress",
        actors["officer"]
    )

    assert response.status_code == 200, response.text

    response = change_status(
        client,
        OFFICER_URL,
        complaint_id,
        "resolved",
        actors["officer"]
    )

    assert response.status_code == 200, response.text

    return response.json()


# ==========================================
# COMPLAINT SCENARIO FIXTURES
# ==========================================


@pytest.fixture
def pending_complaint(
    auth_client,
    actors
):

    return create_complaint(
        auth_client,
        actors["citizen"]
    )


@pytest.fixture
def assigned_complaint(
    auth_client,
    actors,
    pending_complaint
):

    return assign_complaint(
        auth_client,
        pending_complaint["id"],
        actors
    )


@pytest.fixture
def resolved_complaint(
    auth_client,
    actors,
    assigned_complaint
):

    return resolve_complaint(
        auth_client,
        assigned_complaint["id"],
        actors
    )


# ==========================================
# TEST 1
# COMPLETE COMPLAINT LIFECYCLE
# ==========================================


def test_complete_complaint_lifecycle(
    auth_client,
    actors
):

    # Citizen registers complaint.

    complaint = create_complaint(
        auth_client,
        actors["citizen"]
    )

    complaint_id = complaint["id"]

    assert complaint["status"] == "pending"

    assert complaint["officer_id"] is None

    assert complaint["department_id"] == (
        actors["department_id"]
    )

    # Administrator assigns officer.

    assigned = assign_complaint(
        auth_client,
        complaint_id,
        actors
    )

    assert assigned["status"] == "assigned"

    assert assigned["officer_id"] == (
        actors["officer_id"]
    )

    # Administrator modifies priority.

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/priority",
        headers=actors["admin"],
        json={"priority": "high"}
    )

    assert response.status_code == 200

    assert response.json()["priority"] == "high"

    # Officer retrieves assigned complaint.

    response = auth_client.get(
        f"{OFFICER_URL}/{complaint_id}",
        headers=actors["officer"]
    )

    assert response.status_code == 200

    assert response.json()["priority"] == "high"

    # Officer starts investigation and resolves.

    resolved = resolve_complaint(
        auth_client,
        complaint_id,
        actors
    )

    assert resolved["status"] == "resolved"

    assert resolved["resolved_at"] is not None

    # Citizen confirms resolution.

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        actors["citizen"]
    )

    assert response.status_code == 200

    closed = response.json()

    assert closed["status"] == "closed"

    assert closed["resolved_at"] == (
        resolved["resolved_at"]
    )

    assert closed["priority"] == "high"

    # Verify complete history.

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert [
        event["new_status"]
        for event in history
    ] == [
        "pending",
        "assigned",
        "in_progress",
        "resolved",
        "closed"
    ]


# ==========================================
# TEST 2
# CITIZEN REOPENING WORKFLOW
# ==========================================


def test_citizen_reopens_and_closes_complaint(
    auth_client,
    actors,
    resolved_complaint
):

    complaint_id = resolved_complaint["id"]

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "in_progress",
        actors["citizen"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "in_progress"

    assert response.json()["resolved_at"] is None

    # Officer resolves reopened complaint.

    response = change_status(
        auth_client,
        OFFICER_URL,
        complaint_id,
        "resolved",
        actors["officer"]
    )

    assert response.status_code == 200

    assert response.json()["resolved_at"] is not None

    # Citizen closes the complaint.

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        actors["citizen"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "closed"

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert [
        event["new_status"]
        for event in history
    ] == [
        "pending",
        "assigned",
        "in_progress",
        "resolved",
        "in_progress",
        "resolved",
        "closed"
    ]


# ==========================================
# TEST 3
# ADMINISTRATOR REOPENING WORKFLOW
# ==========================================


def test_admin_reopens_resolved_complaint(
    auth_client,
    actors,
    resolved_complaint
):

    complaint_id = resolved_complaint["id"]

    response = change_status(
        auth_client,
        ADMIN_URL,
        complaint_id,
        "in_progress",
        actors["admin"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "in_progress"

    assert response.json()["resolved_at"] is None

    response = change_status(
        auth_client,
        OFFICER_URL,
        complaint_id,
        "resolved",
        actors["officer"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "resolved"

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert len(history) == 6

    assert history[-2]["new_status"] == "in_progress"

    assert history[-1]["new_status"] == "resolved"


# ==========================================
# TEST 4
# REJECTED COMPLAINT PROTECTION
# ==========================================


def test_rejected_complaint_is_terminal(
    auth_client,
    actors,
    pending_complaint
):

    complaint_id = pending_complaint["id"]

    response = change_status(
        auth_client,
        ADMIN_URL,
        complaint_id,
        "rejected",
        actors["admin"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "rejected"

    # Rejected complaint cannot be assigned.

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/assign",
        headers=actors["admin"],
        json={
            "officer_id": actors["officer_id"]
        }
    )

    assert response.status_code == 409

    # Priority cannot be changed.

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/priority",
        headers=actors["admin"],
        json={"priority": "critical"}
    )

    assert response.status_code == 409

    # Rejected complaint cannot be reopened.

    response = change_status(
        auth_client,
        ADMIN_URL,
        complaint_id,
        "in_progress",
        actors["admin"]
    )

    assert response.status_code == 409

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert len(history) == 2

    assert history[-1]["new_status"] == "rejected"


# ==========================================
# TEST 5
# CLOSED COMPLAINT PROTECTION
# ==========================================


def test_closed_complaint_is_terminal(
    auth_client,
    actors,
    resolved_complaint
):

    complaint_id = resolved_complaint["id"]

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        actors["citizen"]
    )

    assert response.status_code == 200

    # Administrator cannot change terminal state.

    response = change_status(
        auth_client,
        ADMIN_URL,
        complaint_id,
        "in_progress",
        actors["admin"]
    )

    assert response.status_code == 409

    # Administrator cannot modify priority.

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/priority",
        headers=actors["admin"],
        json={"priority": "critical"}
    )

    assert response.status_code == 409

    # Citizen cannot reopen closed complaint.

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "in_progress",
        actors["citizen"]
    )

    assert response.status_code == 403

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert len(history) == 5

    assert history[-1]["new_status"] == "closed"


# ==========================================
# TEST 6
# CITIZEN OWNERSHIP ISOLATION
# ==========================================


def test_citizen_cannot_access_another_complaint(
    auth_client,
    actors,
    resolved_complaint
):

    complaint_id = resolved_complaint["id"]

    headers = actors["other_citizen"]

    response = auth_client.get(
        f"{CITIZEN_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{CITIZEN_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{CITIZEN_URL}/reference/"
        f"{resolved_complaint['reference_id']}",
        headers=headers
    )

    assert response.status_code == 404

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        CITIZEN_URL,
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total"] == 0


# ==========================================
# TEST 7
# OFFICER OWNERSHIP ISOLATION
# ==========================================


def test_officer_cannot_access_another_assignment(
    auth_client,
    actors,
    assigned_complaint
):

    complaint_id = assigned_complaint["id"]

    headers = actors["other_officer"]

    response = auth_client.get(
        OFFICER_URL,
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["total"] == 0

    response = auth_client.get(
        f"{OFFICER_URL}/{complaint_id}",
        headers=headers
    )

    assert response.status_code == 404

    response = auth_client.get(
        f"{OFFICER_URL}/{complaint_id}/history",
        headers=headers
    )

    assert response.status_code == 404

    response = change_status(
        auth_client,
        OFFICER_URL,
        complaint_id,
        "in_progress",
        headers
    )

    assert response.status_code == 404

    history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    assert len(history) == 2


# ==========================================
# TEST 8
# INVALID TRANSITION INTEGRITY
# ==========================================


def test_invalid_operations_preserve_state(
    auth_client,
    actors,
    assigned_complaint
):

    complaint_id = assigned_complaint["id"]

    original_history = get_history(
        auth_client,
        complaint_id,
        actors
    )

    # Assigned complaint cannot be resolved directly.

    response = change_status(
        auth_client,
        OFFICER_URL,
        complaint_id,
        "resolved",
        actors["officer"]
    )

    assert response.status_code == 409

    # Officer cannot reject complaint.

    response = change_status(
        auth_client,
        OFFICER_URL,
        complaint_id,
        "rejected",
        actors["officer"]
    )

    assert response.status_code == 403

    # Citizen cannot close assigned complaint.

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        actors["citizen"]
    )

    assert response.status_code == 403

    # Verify original complaint state is preserved.

    response = auth_client.get(
        f"{ADMIN_URL}/{complaint_id}",
        headers=actors["admin"]
    )

    assert response.status_code == 200

    assert response.json()["status"] == "assigned"

    assert response.json()["resolved_at"] is None

    assert response.json()["officer_id"] == (
        actors["officer_id"]
    )

    assert get_history(
        auth_client,
        complaint_id,
        actors
    ) == original_history


# ==========================================
# TEST 9
# CROSS-ROLE DATA CONSISTENCY
# ==========================================


def test_cross_role_complaint_data_consistency(
    auth_client,
    actors,
    assigned_complaint
):

    complaint_id = assigned_complaint["id"]

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/priority",
        headers=actors["admin"],
        json={"priority": "critical"}
    )

    assert response.status_code == 200

    resolved = resolve_complaint(
        auth_client,
        complaint_id,
        actors
    )

    results = []

    for base_url, role in [
        (CITIZEN_URL, "citizen"),
        (ADMIN_URL, "admin"),
        (OFFICER_URL, "officer")
    ]:

        response = auth_client.get(
            f"{base_url}/{complaint_id}",
            headers=actors[role]
        )

        assert response.status_code == 200

        results.append(response.json())

    assert results[0] == results[1] == results[2]

    assert results[0]["status"] == "resolved"

    assert results[0]["priority"] == "critical"

    assert results[0]["resolved_at"] == (
        resolved["resolved_at"]
    )


# ==========================================
# TEST 10
# DATABASE AND HISTORY PERSISTENCE
# ==========================================


def test_complaint_and_history_database_persistence(
    auth_client,
    actors,
    resolved_complaint,
    test_session_factory
):

    complaint_id = resolved_complaint["id"]

    response = change_status(
        auth_client,
        CITIZEN_URL,
        complaint_id,
        "closed",
        actors["citizen"]
    )

    assert response.status_code == 200

    # Open a separate database session.

    with test_session_factory() as db:

        complaint = db.get(
            Complaint,
            complaint_id
        )

        assert complaint is not None

        assert complaint.status == "closed"

        assert complaint.resolved_at is not None

        assert complaint.officer_id == (
            actors["officer_id"]
        )

        assert complaint.department_id == (
            actors["department_id"]
        )

        history = (
            db.query(ComplaintStatusHistory)
            .filter(
                ComplaintStatusHistory.complaint_id
                == complaint_id
            )
            .order_by(
                ComplaintStatusHistory.created_at,
                ComplaintStatusHistory.id
            )
            .all()
        )

        assert len(history) == 5

        assert [
            event.new_status
            for event in history
        ] == [
            "pending",
            "assigned",
            "in_progress",
            "resolved",
            "closed"
        ]

        assert [
            event.previous_status
            for event in history
        ] == [
            None,
            "pending",
            "assigned",
            "in_progress",
            "resolved"
        ]

        roles = [
            db.get(
                User,
                event.changed_by_id
            ).role
            for event in history
        ]

        assert roles == [
            "citizen",
            "admin",
            "officer",
            "officer",
            "citizen"
        ]

        assert history[0].changed_by_id == (
            complaint.citizen_id
        )

        assert history[2].changed_by_id == (
            complaint.officer_id
        )

        assert history[3].changed_by_id == (
            complaint.officer_id
        )

        assert history[4].changed_by_id == (
            complaint.citizen_id
        )