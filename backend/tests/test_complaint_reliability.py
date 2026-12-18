"""Security, regression and reliability tests for complaint management."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from sqlalchemy import select, func

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    User
)

from backend.app.repositories import (
    ComplaintRepository,
    UserRepository,
    DepartmentRepository
)

from backend.app.services import (
    ComplaintService,
    AssignmentService
)

from backend.app.schemas.complaint import (
    ComplaintCreate,
    ComplaintStatusUpdate
)


# ==========================================
# API CONFIGURATION
# ==========================================


BASE_URL = "/api/v1/complaints"

ADMIN_URL = "/api/v1/admin/complaints"


# ==========================================
# AUTHENTICATION FIXTURES
# ==========================================


@pytest.fixture
def citizen_headers(citizen_token):
    return {
        "Authorization": f"Bearer {citizen_token}"
    }


@pytest.fixture
def admin_headers(admin_token):
    return {
        "Authorization": f"Bearer {admin_token}"
    }


# ==========================================
# COMPLAINT FIXTURES
# ==========================================


@pytest.fixture
def complaint_payload():

    return {
        "title": "Large pothole on main road",
        "description": (
            "A large pothole is causing serious "
            "problems for vehicles and pedestrians."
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
        BASE_URL,
        json=complaint_payload,
        headers=citizen_headers
    )

    assert response.status_code == 201, response.text

    return response.json()


# ==========================================
# SERVICE CONSTRUCTION HELPER
# ==========================================


def build_service(db):

    repository = ComplaintRepository(db)

    service = ComplaintService(
        complaints=repository,
        users=UserRepository(db),
        assignment=AssignmentService(
            DepartmentRepository(db)
        )
    )

    return service, repository


# ==========================================
# DATABASE RECORD COUNT HELPER
# ==========================================


def count_records(db, model):

    return db.scalar(
        select(func.count()).select_from(model)
    )


# ==========================================
# TESTS 1-2
# INVALID AND TAMPERED JWT
# ==========================================


@pytest.mark.parametrize(
    "token_type",
    [
        "malformed",
        "tampered"
    ]
)
def test_invalid_jwt_rejected(
    auth_client,
    citizen_token,
    token_type
):

    if token_type == "malformed":

        token = "invalid.jwt.token"

    else:

        header, payload, signature = (
            citizen_token.split(".")
        )

        replacement = (
            "A" if signature[0] != "A" else "B"
        )

        signature = replacement + signature[1:]

        token = (
            f"{header}.{payload}.{signature}"
        )

    response = auth_client.get(
        BASE_URL,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401


# ==========================================
# TEST 3
# EXPIRED ACCESS TOKEN
# ==========================================


def test_expired_token_rejected(
    auth_client,
    citizen_headers,
    monkeypatch
):

    # Verify token is initially valid.

    response = auth_client.get(
        BASE_URL,
        headers=citizen_headers
    )

    assert response.status_code == 200

    # Simulate a future JWT validation clock.

    future_time = (
        datetime.now(timezone.utc)
        + timedelta(days=365)
    )

    class FutureDateTime(datetime):

        @classmethod
        def now(cls, tz=None):

            if tz is None:
                return future_time.replace(
                    tzinfo=None
                )

            return future_time.astimezone(tz)

    with monkeypatch.context() as patch:

        patch.setattr(
            jwt.api_jwt,
            "datetime",
            FutureDateTime
        )

        response = auth_client.get(
            BASE_URL,
            headers=citizen_headers
        )

        assert response.status_code == 401

    # Confirm the normal clock is restored.

    response = auth_client.get(
        BASE_URL,
        headers=citizen_headers
    )

    assert response.status_code == 200


# ==========================================
# TEST 4
# DEACTIVATED ACCOUNT PROTECTION
# ==========================================


def test_deactivated_citizen_token_rejected(
    auth_client,
    citizen_headers,
    created_complaint,
    test_session_factory
):

    citizen_id = created_complaint["citizen_id"]

    with test_session_factory() as db:

        citizen = db.get(User, citizen_id)

        assert citizen is not None

        citizen.is_active = False

        db.commit()

    # Previously issued token must no longer
    # provide access to complaint resources.

    response = auth_client.get(
        BASE_URL,
        headers=citizen_headers
    )

    assert response.status_code == 401


# ==========================================
# TESTS 5-8
# MASS ASSIGNMENT PROTECTION
# ==========================================


@pytest.mark.parametrize(
    "field,value",
    [
        ("citizen_id", 999999),
        ("officer_id", 999999),
        ("status", "resolved"),
        ("priority", "critical")
    ]
)
def test_complaint_protected_fields_rejected(
    auth_client,
    citizen_headers,
    complaint_payload,
    test_session_factory,
    field,
    value
):

    payload = {
        **complaint_payload,
        field: value
    }

    response = auth_client.post(
        BASE_URL,
        json=payload,
        headers=citizen_headers
    )

    assert response.status_code == 422

    # Invalid input must not create records.

    with test_session_factory() as db:

        assert count_records(
            db,
            Complaint
        ) == 0

        assert count_records(
            db,
            ComplaintStatusHistory
        ) == 0


# ==========================================
# TEST 9
# SQL INJECTION SEARCH RESISTANCE
# ==========================================


def test_search_injection_input_is_safe(
    auth_client,
    admin_headers,
    created_complaint
):

    response = auth_client.get(
        ADMIN_URL,
        params={
            "search": "' OR 1=1 --"
        },
        headers=admin_headers
    )

    assert response.status_code == 200

    assert response.json()["total"] == 0

    assert response.json()["items"] == []

    # Original complaint must remain accessible.

    response = auth_client.get(
        f"{ADMIN_URL}/{created_complaint['id']}",
        headers=admin_headers
    )

    assert response.status_code == 200


# ==========================================
# TEST 10
# LITERAL SEARCH CHARACTER HANDLING
# ==========================================


def test_search_percent_character_is_literal(
    auth_client,
    citizen_headers,
    admin_headers,
    complaint_payload
):

    complaint_ids = []

    for title in [
        "Pothole 100% blocked",
        "Pothole 100X blocked"
    ]:

        response = auth_client.post(
            BASE_URL,
            json={
                **complaint_payload,
                "title": title
            },
            headers=citizen_headers
        )

        assert response.status_code == 201

        complaint_ids.append(
            response.json()["id"]
        )

    response = auth_client.get(
        ADMIN_URL,
        params={"search": "100%"},
        headers=admin_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 1

    assert result["items"][0]["id"] == (
        complaint_ids[0]
    )


# ==========================================
# TESTS 11-13
# GEOGRAPHIC VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "coordinates",
    [
        {
            "latitude": 91,
            "longitude": 77.5946
        },
        {
            "latitude": 12.9716,
            "longitude": -181
        },
        {
            "latitude": 12.9716,
            "longitude": None
        }
    ]
)
def test_invalid_coordinates_rejected(
    auth_client,
    citizen_headers,
    complaint_payload,
    coordinates
):

    response = auth_client.post(
        BASE_URL,
        json={
            **complaint_payload,
            **coordinates
        },
        headers=citizen_headers
    )

    assert response.status_code == 422


# ==========================================
# TESTS 14-16
# PAGINATION BOUNDARY VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "params",
    [
        {"skip": -1},
        {"limit": 0},
        {"limit": 101}
    ]
)
def test_invalid_pagination_rejected(
    auth_client,
    citizen_headers,
    params
):

    response = auth_client.get(
        BASE_URL,
        params=params,
        headers=citizen_headers
    )

    assert response.status_code == 422


# ==========================================
# TEST 17
# UNAUTHORIZED OWNERSHIP FILTER
# ==========================================


def test_citizen_cannot_override_ownership_filter(
    auth_client,
    citizen_headers
):

    response = auth_client.get(
        BASE_URL,
        params={
            "citizen_id": 999999
        },
        headers=citizen_headers
    )

    assert response.status_code == 422


# ==========================================
# TEST 18
# COMPLAINT REFERENCE UNIQUENESS
# ==========================================


def test_complaint_references_are_unique(
    auth_client,
    citizen_headers,
    complaint_payload,
    test_session_factory
):

    references = []

    for index in range(10):

        response = auth_client.post(
            BASE_URL,
            json={
                **complaint_payload,
                "title": (
                    f"Pothole complaint number {index}"
                )
            },
            headers=citizen_headers
        )

        assert response.status_code == 201

        reference = response.json()["reference_id"]

        assert reference.startswith("CIV-")

        references.append(reference)

    assert len(references) == 10

    assert len(set(references)) == 10

    with test_session_factory() as db:

        assert count_records(
            db,
            Complaint
        ) == 10

        assert count_records(
            db,
            ComplaintStatusHistory
        ) == 10


# ==========================================
# TEST 19
# COMPLAINT CREATION TRANSACTION ROLLBACK
# ==========================================


def test_creation_rolls_back_when_history_fails(
    auth_client,
    citizen_headers,
    created_complaint,
    complaint_payload,
    test_session_factory,
    monkeypatch
):

    citizen_id = created_complaint["citizen_id"]

    with test_session_factory() as db:

        citizen = db.get(User, citizen_id)

        assert citizen is not None

        service, repository = build_service(db)

        original_add_history = (
            repository.add_history
        )

        def failing_add_history(history):

            # Write history inside the transaction,
            # then simulate a failure before commit.

            original_add_history(history)

            raise RuntimeError(
                "Simulated history write failure"
            )

        with monkeypatch.context() as patch:

            patch.setattr(
                repository,
                "add_history",
                failing_add_history
            )

            with pytest.raises(
                RuntimeError,
                match="Simulated history write failure"
            ):

                service.create_complaint(
                    data=ComplaintCreate(
                        **complaint_payload
                    ),
                    actor=citizen
                )

        # Inspect the persisted state independently.

        with test_session_factory() as verification_db:

            assert count_records(
                verification_db,
                Complaint
            ) == 1

            assert count_records(
                verification_db,
                ComplaintStatusHistory
            ) == 1

        # Confirm the same service can recover
        # after the failed transaction.

        recovered = service.create_complaint(
            data=ComplaintCreate(
                **complaint_payload
            ),
            actor=citizen
        )

        assert recovered.status == "pending"

    # The recovered complaint must be persisted.

    response = auth_client.get(
        BASE_URL,
        headers=citizen_headers
    )

    assert response.status_code == 200

    assert response.json()["total"] == 2

    with test_session_factory() as db:

        assert count_records(
            db,
            ComplaintStatusHistory
        ) == 2


# ==========================================
# TEST 20
# STATUS UPDATE TRANSACTION ROLLBACK
# ==========================================


def test_status_update_rolls_back_when_history_fails(
    auth_client,
    admin_headers,
    created_complaint,
    test_session_factory,
    monkeypatch
):

    complaint_id = created_complaint["id"]

    with test_session_factory() as db:

        admin = UserRepository(db).get_by_email(
            "admin@example.com"
        )

        assert admin is not None

        service, repository = build_service(db)

        original_add_history = (
            repository.add_history
        )

        def failing_add_history(history):

            original_add_history(history)

            raise RuntimeError(
                "Simulated status history failure"
            )

        with monkeypatch.context() as patch:

            patch.setattr(
                repository,
                "add_history",
                failing_add_history
            )

            with pytest.raises(
                RuntimeError,
                match="Simulated status history failure"
            ):

                service.update_status(
                    complaint_id=complaint_id,
                    data=ComplaintStatusUpdate(
                        status="rejected",
                        remarks="Simulated rollback test."
                    ),
                    actor=admin
                )

    # Failed operation must not change complaint state.

    response = auth_client.get(
        f"{ADMIN_URL}/{complaint_id}",
        headers=admin_headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "pending"

    response = auth_client.get(
        f"{ADMIN_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    assert len(response.json()) == 1

    # Retry through the normal HTTP API.

    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/status",
        json={
            "status": "rejected",
            "remarks": "Successful retry after rollback."
        },
        headers=admin_headers
    )

    assert response.status_code == 200

    assert response.json()["status"] == "rejected"

    response = auth_client.get(
        f"{ADMIN_URL}/{complaint_id}/history",
        headers=admin_headers
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 2

    assert history[-1]["previous_status"] == "pending"

    assert history[-1]["new_status"] == "rejected"

def test_stale_assignment_cannot_overwrite_rejection(
    test_session_factory, created_complaint
):
    """Two sessions read pending; the losing assignment must roll back."""
    from backend.app.core.exceptions import ConflictException
    from backend.app.models import Notification
    from backend.app.schemas.complaint import ComplaintAssign

    complaint_id = created_complaint["id"]
    with test_session_factory() as setup:
        row = setup.get(Complaint, complaint_id)
        officer = User(
            name="Concurrent Test Officer",
            email="concurrent-officer@example.com",
            phone="9876500012",
            password_hash="test-only-not-used-for-authentication",
            role="officer",
            department_id=row.department_id,
            is_active=True,
        )
        setup.add(officer)
        setup.commit()
        officer_id = officer.id
        admin_id = setup.scalar(select(User.id).where(User.role == "admin"))

    with test_session_factory() as loser, test_session_factory() as winner:
        # Keep both ORM objects alive, so neither service silently rereads
        # the complaint between status validation and its write.
        stale = loser.get(Complaint, complaint_id)
        fresh = winner.get(Complaint, complaint_id)
        assert stale.status == fresh.status == "pending"

        winning_service, _ = build_service(winner)
        losing_service, _ = build_service(loser)
        winning_service.update_status(
            complaint_id,
            ComplaintStatusUpdate(status="rejected", remarks="Duplicate report"),
            winner.get(User, admin_id),
        )

        with pytest.raises(ConflictException, match="changed by another request"):
            losing_service.assign_officer(
                complaint_id,
                ComplaintAssign(officer_id=officer_id),
                loser.get(User, admin_id),
            )

        # A successful read also proves the failed write was rolled back.
        persisted = loser.get(Complaint, complaint_id)
        assert persisted.status == "rejected"
        assert persisted.officer_id is None
        assert persisted.version_id == 2

        history = loser.scalars(
            select(ComplaintStatusHistory)
            .where(ComplaintStatusHistory.complaint_id == complaint_id)
            .order_by(ComplaintStatusHistory.id)
        ).all()
        assert [(event.previous_status, event.new_status) for event in history] == [
            (None, "pending"),
            ("pending", "rejected"),
        ]
        notifications = loser.scalars(
            select(Notification.event_type)
            .where(Notification.complaint_id == complaint_id)
            .order_by(Notification.id)
        ).all()
        assert notifications == ["complaint_registered", "complaint_rejected"]


def test_stale_priority_write_returns_http_409(
    auth_client, admin_headers, test_session_factory, created_complaint, monkeypatch
):
    """Inject a competing commit between the request's read and flush."""
    complaint_id = created_complaint["id"]
    original_update = ComplaintRepository.update

    def competing_update(repository, complaint):
        with test_session_factory() as competing:
            winner = competing.get(Complaint, complaint.id)
            winner.priority = "critical"
            competing.commit()
        return original_update(repository, complaint)

    monkeypatch.setattr(ComplaintRepository, "update", competing_update)
    response = auth_client.patch(
        f"{ADMIN_URL}/{complaint_id}/priority",
        json={"priority": "high"},
        headers=admin_headers,
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CONFLICT"
    assert "changed by another request" in response.json()["error"]["message"]
    with test_session_factory() as verify:
        current = verify.get(Complaint, complaint_id)
        assert current.priority == "critical"
        assert current.version_id == 2
