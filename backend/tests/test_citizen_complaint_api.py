"""HTTP integration tests for citizen complaint APIs."""

import pytest

from backend.app.core.security import hash_password

from backend.app.models import User

from backend.app.repositories import (
    ComplaintRepository,
    UserRepository,
    DepartmentRepository
)

from backend.app.schemas.complaint import (
    ComplaintAssign,
    ComplaintStatusUpdate
)

from backend.app.services import (
    ComplaintService,
    AssignmentService
)


# ==========================================
# API CONFIGURATION
# ==========================================


COMPLAINTS_URL = "/api/v1/complaints"

AUTH_URL = "/api/v1/auth"


# ==========================================
# HELPER FUNCTIONS
# ==========================================


def auth_headers(token):

    """Construct authorization request headers."""

    return {
        "Authorization": f"Bearer {token}"
    }


# ==========================================
# TEST PAYLOAD FIXTURE
# ==========================================


@pytest.fixture
def complaint_api_payload():

    return {

        "title": "Large pothole on main road",

        "description": (
            "A large pothole is causing difficulties "
            "for vehicles and pedestrians."
        ),

        "category": "pothole",

        "address": "Fictional Main Road, Bengaluru",

        "latitude": 12.9716,

        "longitude": 77.5946
    }


# ==========================================
# ADDITIONAL CITIZEN FIXTURE
# ==========================================


@pytest.fixture
def other_citizen_token(auth_client):

    data = {

        "name": "Second Test Citizen",

        "email": "second_citizen@example.com",

        "phone": "9876530001",

        "password": "SecondCitizen#2026"
    }

    response = auth_client.post(

        f"{AUTH_URL}/register",

        json=data
    )

    assert response.status_code == 201

    response = auth_client.post(

        f"{AUTH_URL}/login",

        data={

            "username": data["email"],

            "password": data["password"]
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]


# ==========================================
# OFFICER AUTHENTICATION FIXTURE
# ==========================================


@pytest.fixture
def complaint_officer_token(
    auth_client,
    test_session_factory
):

    email = "complaint_officer@example.com"

    password = "ComplaintOfficer#2026"

    with test_session_factory() as db:

        department = DepartmentRepository(
            db
        ).get_by_name(
            "Road Maintenance"
        )

        assert department is not None

        officer = User(

            name="Complaint Test Officer",

            email=email,

            phone="9876530002",

            password_hash=hash_password(
                password
            ),

            role="officer",

            department_id=department.id,

            is_active=True
        )

        db.add(officer)

        db.commit()

    response = auth_client.post(

        f"{AUTH_URL}/login",

        data={

            "username": email,

            "password": password
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]


# ==========================================
# SAVED COMPLAINT FIXTURE
# ==========================================


@pytest.fixture
def api_complaint(
    auth_client,
    citizen_token,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 201, (
        response.text
    )

    return response.json()


# ==========================================
# RESOLVED COMPLAINT FIXTURE
# ==========================================


@pytest.fixture
def resolved_api_complaint(
    api_complaint,
    complaint_officer_token,
    test_session_factory
):

    """
    Prepare a resolved complaint through the service layer.

    Administrator and officer complaint REST APIs are
    intentionally not implemented until Steps 11 and 12.
    """

    complaint_id = api_complaint["id"]

    with test_session_factory() as db:

        users = UserRepository(db)

        repository = ComplaintRepository(db)

        assignment = AssignmentService(
            DepartmentRepository(db)
        )

        service = ComplaintService(

            complaints=repository,

            users=users,

            assignment=assignment
        )

        admin = users.get_by_email(
            "admin@example.com"
        )

        officer = users.get_by_email(
            "complaint_officer@example.com"
        )

        assert admin is not None

        assert officer is not None

        service.assign_officer(

            complaint_id,

            ComplaintAssign(
                officer_id=officer.id
            ),

            admin
        )

        service.update_status(

            complaint_id,

            ComplaintStatusUpdate(

                status="in_progress",

                remarks="Investigation started."
            ),

            officer
        )

        complaint = service.update_status(

            complaint_id,

            ComplaintStatusUpdate(

                status="resolved",

                remarks="Road repair completed."
            ),

            officer
        )

        assert complaint.status == "resolved"

        assert complaint.resolved_at is not None

    return complaint_id


# ==========================================
# COMPLAINT CREATION TESTS
# ==========================================


# Test 1

def test_api_create_complaint(
    auth_client,
    citizen_token,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0

    assert data["reference_id"].startswith(
        "CIV-"
    )

    assert data["title"] == (
        complaint_api_payload["title"]
    )

    assert data["category"] == "pothole"

    assert data["status"] == "pending"

    assert data["priority"] == "medium"

    assert data["officer_id"] is None

    assert data["resolved_at"] is None

    assert data["latitude"] == pytest.approx(
        12.9716
    )

    assert data["longitude"] == pytest.approx(
        77.5946
    )

    assert "password_hash" not in data


# Test 2

def test_api_automatic_department_assignment(
    api_complaint,
    test_session_factory
):

    with test_session_factory() as db:

        department = DepartmentRepository(
            db
        ).get_by_name(
            "Road Maintenance"
        )

        assert department is not None

        assert api_complaint["department_id"] == (
            department.id
        )


# Test 3

def test_api_initial_history_created(
    auth_client,
    citizen_token,
    api_complaint
):

    complaint_id = api_complaint["id"]

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}/history",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 1

    assert history[0]["previous_status"] is None

    assert history[0]["new_status"] == "pending"

    assert history[0]["changed_by_id"] == (
        api_complaint["citizen_id"]
    )


# ==========================================
# AUTHENTICATION AND ROLE TESTS
# ==========================================


# Test 4

def test_api_creation_requires_authentication(
    auth_client,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload
    )

    assert response.status_code == 401


# Test 5

def test_api_invalid_access_token(
    auth_client
):

    response = auth_client.get(

        COMPLAINTS_URL,

        headers=auth_headers(
            "invalid-access-token"
        )
    )

    assert response.status_code == 401


# Test 6

def test_api_admin_cannot_create_citizen_complaint(
    auth_client,
    admin_token,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            admin_token
        )
    )

    assert response.status_code == 403


# Test 7

def test_api_officer_cannot_create_citizen_complaint(
    auth_client,
    complaint_officer_token,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            complaint_officer_token
        )
    )

    assert response.status_code == 403


# ==========================================
# REQUEST VALIDATION TESTS
# ==========================================


# Test 8

def test_api_invalid_complaint_category(
    auth_client,
    citizen_token,
    complaint_api_payload
):

    data = {

        **complaint_api_payload,

        "category": "invalid-category"
    }

    response = auth_client.post(

        COMPLAINTS_URL,

        json=data,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 422


# Test 9

def test_api_invalid_complaint_title(
    auth_client,
    citizen_token,
    complaint_api_payload
):

    data = {

        **complaint_api_payload,

        "title": "abc"
    }

    response = auth_client.post(

        COMPLAINTS_URL,

        json=data,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 422


# Test 10

def test_api_incomplete_coordinates(
    auth_client,
    citizen_token,
    complaint_api_payload
):

    data = {

        **complaint_api_payload,

        "longitude": None
    }

    response = auth_client.post(

        COMPLAINTS_URL,

        json=data,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 422


# Test 11

def test_api_rejects_privileged_creation_fields(
    auth_client,
    citizen_token,
    complaint_api_payload,
    test_session_factory
):

    privileged_fields = {

        "citizen_id": 999,

        "department_id": 999,

        "officer_id": 999,

        "status": "resolved",

        "priority": "critical",

        "reference_id": "CIV-UNAUTHORIZED"
    }

    for field, value in privileged_fields.items():

        data = {

            **complaint_api_payload,

            field: value
        }

        response = auth_client.post(

            COMPLAINTS_URL,

            json=data,

            headers=auth_headers(
                citizen_token
            )
        )

        assert response.status_code == 422

    with test_session_factory() as db:

        from backend.app.schemas.complaint import (
            ComplaintFilter
        )

        assert ComplaintRepository(db).count(
            ComplaintFilter()
        ) == 0


# ==========================================
# COMPLAINT LISTING TESTS
# ==========================================


# Test 12

def test_api_list_my_complaints(
    auth_client,
    citizen_token,
    api_complaint
):

    response = auth_client.get(

        COMPLAINTS_URL,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1

    assert len(data["items"]) == 1

    assert data["items"][0]["id"] == (
        api_complaint["id"]
    )

    assert data["skip"] == 0

    assert data["limit"] == 20

    assert "description" not in data["items"][0]


# Test 13

def test_api_empty_complaint_list(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        COMPLAINTS_URL,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["items"] == []

    assert response.json()["total"] == 0


# Test 14

def test_api_list_ownership_scope(
    auth_client,
    citizen_token,
    other_citizen_token,
    api_complaint,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            other_citizen_token
        )
    )

    assert response.status_code == 201

    other_complaint = response.json()

    response = auth_client.get(

        COMPLAINTS_URL,

        headers=auth_headers(
            citizen_token
        )
    )

    data = response.json()

    assert response.status_code == 200

    assert data["total"] == 1

    ids = [
        item["id"]
        for item in data["items"]
    ]

    assert api_complaint["id"] in ids

    assert other_complaint["id"] not in ids


# Test 15

def test_api_filter_complaints(
    auth_client,
    citizen_token,
    api_complaint
):

    response = auth_client.get(

        COMPLAINTS_URL,

        params={

            "category": "pothole",

            "status": "pending",

            "priority": "medium"
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["total"] == 1

    response = auth_client.get(

        COMPLAINTS_URL,

        params={
            "status": "resolved"
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["total"] == 0


# Test 16

def test_api_search_complaints(
    auth_client,
    citizen_token,
    api_complaint
):

    response = auth_client.get(

        COMPLAINTS_URL,

        params={
            "search": "POTHOLE"
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["total"] == 1

    assert response.json()["items"][0]["id"] == (
        api_complaint["id"]
    )


# Test 17

def test_api_complaint_pagination(
    auth_client,
    citizen_token,
    api_complaint,
    complaint_api_payload
):

    response = auth_client.post(

        COMPLAINTS_URL,

        json=complaint_api_payload,

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 201

    first_page = auth_client.get(

        COMPLAINTS_URL,

        params={
            "skip": 0,
            "limit": 1
        },

        headers=auth_headers(
            citizen_token
        )
    )

    second_page = auth_client.get(

        COMPLAINTS_URL,

        params={
            "skip": 1,
            "limit": 1
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert first_page.status_code == 200

    assert second_page.status_code == 200

    first = first_page.json()

    second = second_page.json()

    assert first["total"] == 2

    assert second["total"] == 2

    assert len(first["items"]) == 1

    assert len(second["items"]) == 1

    assert first["items"][0]["id"] != (
        second["items"][0]["id"]
    )


# Test 18

def test_api_invalid_query_parameters(
    auth_client,
    citizen_token
):

    invalid_parameters = [

        {"skip": -1},

        {"limit": 0},

        {"limit": 101},

        {"status": "unknown"},

        {"category": "unknown"},

        {"department_id": 0},

        {"search": "a"},

        {"search": "   "},

        {"citizen_id": 999}
    ]

    for parameters in invalid_parameters:

        response = auth_client.get(

            COMPLAINTS_URL,

            params=parameters,

            headers=auth_headers(
                citizen_token
            )
        )

        assert response.status_code == 422, (
            f"{parameters}: {response.text}"
        )


# ==========================================
# COMPLAINT DETAIL TESTS
# ==========================================


# Test 19

def test_api_get_complaint_by_id(
    auth_client,
    citizen_token,
    api_complaint
):

    complaint_id = api_complaint["id"]

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["id"] == complaint_id

    assert "description" in response.json()

    assert "address" in response.json()


# Test 20

def test_api_get_missing_complaint(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        f"{COMPLAINTS_URL}/999999",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 404


# Test 21

def test_api_invalid_complaint_id(
    auth_client,
    citizen_token
):

    for invalid_id in ["0", "-1", "invalid"]:

        response = auth_client.get(

            f"{COMPLAINTS_URL}/{invalid_id}",

            headers=auth_headers(
                citizen_token
            )
        )

        assert response.status_code == 422


# Test 22

def test_api_other_citizen_cannot_view_complaint(
    auth_client,
    other_citizen_token,
    api_complaint
):

    complaint_id = api_complaint["id"]

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}",

        headers=auth_headers(
            other_citizen_token
        )
    )

    assert response.status_code == 404


# ==========================================
# COMPLAINT REFERENCE TRACKING TESTS
# ==========================================


# Test 23

def test_api_track_complaint_by_reference(
    auth_client,
    citizen_token,
    api_complaint
):

    reference = api_complaint[
        "reference_id"
    ].lower()

    response = auth_client.get(

        f"{COMPLAINTS_URL}/reference/{reference}",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["id"] == (
        api_complaint["id"]
    )


# Test 24

def test_api_missing_complaint_reference(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        f"{COMPLAINTS_URL}/reference/CIV-NOT-FOUND",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 404


# Test 25

def test_api_other_citizen_reference_denied(
    auth_client,
    other_citizen_token,
    api_complaint
):

    reference = api_complaint["reference_id"]

    response = auth_client.get(

        f"{COMPLAINTS_URL}/reference/{reference}",

        headers=auth_headers(
            other_citizen_token
        )
    )

    assert response.status_code == 404


# ==========================================
# HISTORY AUTHORIZATION TESTS
# ==========================================


# Test 26

def test_api_other_citizen_history_denied(
    auth_client,
    other_citizen_token,
    api_complaint
):

    complaint_id = api_complaint["id"]

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}/history",

        headers=auth_headers(
            other_citizen_token
        )
    )

    assert response.status_code == 404


# ==========================================
# CITIZEN STATUS UPDATE TESTS
# ==========================================


# Test 27

def test_api_citizen_cannot_resolve_complaint(
    auth_client,
    citizen_token,
    api_complaint
):

    complaint_id = api_complaint["id"]

    response = auth_client.patch(

        f"{COMPLAINTS_URL}/{complaint_id}/status",

        json={

            "status": "resolved",

            "remarks": "Unauthorized resolution."
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 403

    # Verify complaint status remains unchanged.

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["status"] == "pending"


# Test 28

def test_api_citizen_close_resolved_complaint(
    auth_client,
    citizen_token,
    resolved_api_complaint
):

    complaint_id = resolved_api_complaint

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    resolution_timestamp = (
        response.json()["resolved_at"]
    )

    response = auth_client.patch(

        f"{COMPLAINTS_URL}/{complaint_id}/status",

        json={

            "status": "closed",

            "remarks": "Road repair verified successfully."
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "closed"

    assert data["resolved_at"] == resolution_timestamp

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}/history",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 5

    assert history[-1]["previous_status"] == (
        "resolved"
    )

    assert history[-1]["new_status"] == "closed"


# Test 29

def test_api_citizen_reopen_resolved_complaint(
    auth_client,
    citizen_token,
    resolved_api_complaint
):

    complaint_id = resolved_api_complaint

    response = auth_client.patch(

        f"{COMPLAINTS_URL}/{complaint_id}/status",

        json={

            "status": "in_progress",

            "remarks": "The road still requires repairs."
        },

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "in_progress"

    assert data["resolved_at"] is None

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}/history",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 5

    assert history[-1]["previous_status"] == (
        "resolved"
    )

    assert history[-1]["new_status"] == (
        "in_progress"
    )


# Test 30

def test_api_other_citizen_status_update_denied(
    auth_client,
    citizen_token,
    other_citizen_token,
    resolved_api_complaint
):

    complaint_id = resolved_api_complaint

    response = auth_client.patch(

        f"{COMPLAINTS_URL}/{complaint_id}/status",

        json={

            "status": "closed",

            "remarks": "Unauthorized closure attempt."
        },

        headers=auth_headers(
            other_citizen_token
        )
    )

    assert response.status_code == 404

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert response.json()["status"] == "resolved"

    response = auth_client.get(

        f"{COMPLAINTS_URL}/{complaint_id}/history",

        headers=auth_headers(
            citizen_token
        )
    )

    assert response.status_code == 200

    assert len(response.json()) == 4

@pytest.fixture
def citizen_headers(citizen_token):
    return auth_headers(citizen_token)


@pytest.fixture
def other_citizen_headers(auth_client):
    payload = {
        "name": "Second Test Citizen",
        "email": "second_api@example.com",
        "phone": "9876530001",
        "password": "SecondCitizen#2026"
    }

    response = auth_client.post(
        "/api/v1/auth/register",
        json=payload
    )

    assert response.status_code == 201

    response = auth_client.post(
        "/api/v1/auth/login",
        data={
            "username": payload["email"],
            "password": payload["password"]
        }
    )

    assert response.status_code == 200

    return auth_headers(response.json()["access_token"])

@pytest.fixture
def officer_headers(auth_client, test_session_factory):

    password = "ApiOfficer#2026"

    with test_session_factory() as db:

        officer = User(
            name="API Test Officer",
            email="api_officer@example.com",
            phone="9876530002",
            password_hash=hash_password(password),
            role="officer",
            department_id=1,
            is_active=True
        )

        db.add(officer)
        db.commit()

    response = auth_client.post(
        "/api/v1/auth/login",
        data={
            "username": "api_officer@example.com",
            "password": password
        }
    )

    assert response.status_code == 200

    return auth_headers(response.json()["access_token"])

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


@pytest.fixture
def created_complaint(
    auth_client,
    citizen_headers,
    complaint_payload
):
    response = auth_client.post(
        "/api/v1/complaints",
        json=complaint_payload,
        headers=citizen_headers
    )

    assert response.status_code == 201, response.text

    return response.json()