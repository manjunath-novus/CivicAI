"""Integration tests for CivicAI complaint business logic."""

from unittest.mock import patch

import pytest

from backend.app.core.exceptions import (
    CivicAIException,
    ConflictException,
    ForbiddenException,
    ResourceNotFoundException
)

from backend.app.core.security import hash_password

from backend.app.models import (
    Department,
    User
)

from backend.app.repositories import (
    ComplaintRepository,
    UserRepository,
    DepartmentRepository
)

from backend.app.schemas.complaint import (
    ComplaintCreate,
    ComplaintAssign,
    ComplaintStatusUpdate,
    ComplaintPriorityUpdate,
    ComplaintFilter
)

from backend.app.services import (
    ComplaintService,
    AssignmentService
)


# ==========================================
# SERVICE TEST FIXTURE
# ==========================================


@pytest.fixture
def service_context(test_session_factory):

    """Provide an isolated complaint service environment."""

    with test_session_factory() as db:

        users = UserRepository(db)

        departments = DepartmentRepository(db)

        complaints = ComplaintRepository(db)

        assignment = AssignmentService(
            departments
        )

        service = ComplaintService(

            complaints=complaints,

            users=users,

            assignment=assignment
        )

        road = departments.get_by_name(
            "Road Maintenance"
        )

        assert road is not None

        admin = users.get_by_email(
            "admin@example.com"
        )

        assert admin is not None

        password = hash_password(
            "ServiceTest#2026"
        )

        electrical = Department(

            name="Electrical",

            description="Streetlight maintenance",

            is_active=True
        )

        db.add(electrical)

        db.flush()

        citizen = User(

            name="Test Citizen One",

            email="service_citizen1@example.com",

            phone="9876510001",

            password_hash=password,

            role="citizen",

            is_active=True
        )

        other_citizen = User(

            name="Test Citizen Two",

            email="service_citizen2@example.com",

            phone="9876510002",

            password_hash=password,

            role="citizen",

            is_active=True
        )

        officer = User(

            name="Road Officer",

            email="service_officer1@example.com",

            phone="9876510003",

            password_hash=password,

            role="officer",

            department_id=road.id,

            is_active=True
        )

        other_officer = User(

            name="Electrical Officer",

            email="service_officer2@example.com",

            phone="9876510004",

            password_hash=password,

            role="officer",

            department_id=electrical.id,

            is_active=True
        )

        db.add_all([

            citizen,

            other_citizen,

            officer,

            other_officer
        ])

        db.commit()

        yield {

            "db": db,

            "service": service,

            "repository": complaints,

            "admin": admin,

            "citizen": citizen,

            "other_citizen": other_citizen,

            "officer": officer,

            "other_officer": other_officer,

            "road": road,

            "electrical": electrical
        }


# ==========================================
# COMPLAINT REQUEST FIXTURE
# ==========================================


@pytest.fixture
def complaint_payload():

    return ComplaintCreate(

        title="Large pothole on main road",

        description=(
            "A large pothole is causing problems "
            "for vehicles and pedestrians."
        ),

        category="pothole",

        address="Fictional Main Road, Bengaluru",

        latitude=12.9716,

        longitude=77.5946
    )


# ==========================================
# SAVED COMPLAINT FIXTURE
# ==========================================


@pytest.fixture
def saved_complaint(
    service_context,
    complaint_payload
):

    return service_context[
        "service"
    ].create_complaint(

        complaint_payload,

        service_context["citizen"]
    )


# ==========================================
# HELPER FUNCTIONS
# ==========================================


def assign_complaint(context, complaint):

    return context["service"].assign_officer(

        complaint.id,

        ComplaintAssign(

            officer_id=context["officer"].id,

            remarks="Assigned to road officer."
        ),

        context["admin"]
    )


def start_complaint(context, complaint):

    return context["service"].update_status(

        complaint.id,

        ComplaintStatusUpdate(

            status="in_progress",

            remarks="Investigation started."
        ),

        context["officer"]
    )


def resolve_complaint(context, complaint):

    return context["service"].update_status(

        complaint.id,

        ComplaintStatusUpdate(

            status="resolved",

            remarks="Road repair completed."
        ),

        context["officer"]
    )


# ==========================================
# COMPLAINT CREATION TESTS
# ==========================================


# Test 1

def test_service_create_complaint(
    service_context,
    saved_complaint
):

    assert saved_complaint.id is not None

    assert saved_complaint.reference_id.startswith(
        "CIV-"
    )

    assert saved_complaint.citizen_id == (
        service_context["citizen"].id
    )

    assert saved_complaint.status == "pending"

    assert saved_complaint.officer_id is None


# Test 2

def test_service_automatic_department_assignment(
    service_context,
    saved_complaint
):

    assert saved_complaint.department_id == (
        service_context["road"].id
    )

    assert saved_complaint.department.name == (
        "Road Maintenance"
    )

    assert saved_complaint.priority == "medium"


# Test 3

def test_service_creates_initial_history(
    service_context,
    saved_complaint
):

    history = service_context[
        "service"
    ].get_complaint_history(

        saved_complaint.id,

        service_context["citizen"]
    )

    assert len(history) == 1

    assert history[0].previous_status is None

    assert history[0].new_status == "pending"

    assert history[0].changed_by_id == (
        service_context["citizen"].id
    )


# Test 4

def test_service_rejects_non_citizen_creation(
    service_context,
    complaint_payload
):

    with pytest.raises(ForbiddenException):

        service_context[
            "service"
        ].create_complaint(

            complaint_payload,

            service_context["admin"]
        )


# Test 5

def test_service_inactive_citizen_rejected(
    service_context,
    complaint_payload
):

    service_context["citizen"].is_active = False

    service_context["db"].commit()

    with pytest.raises(ForbiddenException):

        service_context[
            "service"
        ].create_complaint(

            complaint_payload,

            service_context["citizen"]
        )


# Test 6

def test_service_unavailable_department(
    service_context,
    complaint_payload
):

    service_context["road"].is_active = False

    service_context["db"].commit()

    with pytest.raises(CivicAIException) as error:

        service_context[
            "service"
        ].create_complaint(

            complaint_payload,

            service_context["citizen"]
        )

    assert error.value.status_code == 503

    assert error.value.error_code == (
        "DEPARTMENT_INACTIVE"
    )

    assert service_context["repository"].count(
        ComplaintFilter()
    ) == 0


# ==========================================
# RETRIEVAL AND LISTING TESTS
# ==========================================


# Test 7

def test_service_get_complaint(
    service_context,
    saved_complaint
):

    result = service_context[
        "service"
    ].get_complaint(

        saved_complaint.id,

        service_context["citizen"]
    )

    assert result.id == saved_complaint.id


# Test 8

def test_service_get_by_reference(
    service_context,
    saved_complaint
):

    result = service_context[
        "service"
    ].get_by_reference(

        saved_complaint.reference_id.lower(),

        service_context["citizen"]
    )

    assert result.id == saved_complaint.id


# Test 9

def test_service_missing_complaint(
    service_context
):

    with pytest.raises(ResourceNotFoundException):

        service_context[
            "service"
        ].get_complaint(

            999999,

            service_context["citizen"]
        )


# Test 10

def test_service_citizen_cannot_view_other_complaint(
    service_context,
    saved_complaint
):

    with pytest.raises(ResourceNotFoundException):

        service_context[
            "service"
        ].get_complaint(

            saved_complaint.id,

            service_context["other_citizen"]
        )


# Test 11

def test_service_admin_can_view_complaint(
    service_context,
    saved_complaint
):

    result = service_context[
        "service"
    ].get_complaint(

        saved_complaint.id,

        service_context["admin"]
    )

    assert result.id == saved_complaint.id


# Test 12

def test_service_citizen_listing_scope(
    service_context,
    saved_complaint,
    complaint_payload
):

    service = service_context["service"]

    service.create_complaint(

        complaint_payload,

        service_context["other_citizen"]
    )

    result = service.list_complaints(

        ComplaintFilter(),

        service_context["citizen"]
    )

    assert result.total == 1

    assert len(result.items) == 1

    assert result.items[0].id == saved_complaint.id


# Test 13

def test_service_admin_listing_and_pagination(
    service_context,
    saved_complaint,
    complaint_payload
):

    service = service_context["service"]

    service.create_complaint(

        complaint_payload,

        service_context["other_citizen"]
    )

    result = service.list_complaints(

        ComplaintFilter(

            limit=1,

            skip=0
        ),

        service_context["admin"]
    )

    assert result.total == 2

    assert len(result.items) == 1

    assert result.limit == 1


# ==========================================
# OFFICER ASSIGNMENT TESTS
# ==========================================


# Test 14

def test_service_assign_officer(
    service_context,
    saved_complaint
):

    complaint = assign_complaint(

        service_context,

        saved_complaint
    )

    assert complaint.officer_id == (
        service_context["officer"].id
    )

    assert complaint.status == "assigned"

    history = service_context[
        "service"
    ].get_complaint_history(

        complaint.id,

        service_context["admin"]
    )

    assert len(history) == 2

    assert history[-1].previous_status == "pending"

    assert history[-1].new_status == "assigned"

    assert history[-1].changed_by_id == (
        service_context["admin"].id
    )


# Test 15

def test_service_missing_officer(
    service_context,
    saved_complaint
):

    with pytest.raises(ResourceNotFoundException):

        service_context[
            "service"
        ].assign_officer(

            saved_complaint.id,

            ComplaintAssign(officer_id=999999),

            service_context["admin"]
        )


# Test 16

def test_service_rejects_non_officer_assignment(
    service_context,
    saved_complaint
):

    with pytest.raises(ConflictException):

        service_context[
            "service"
        ].assign_officer(

            saved_complaint.id,

            ComplaintAssign(
                officer_id=service_context["citizen"].id
            ),

            service_context["admin"]
        )


# Test 17

def test_service_rejects_wrong_department_officer(
    service_context,
    saved_complaint
):

    with pytest.raises(ConflictException):

        service_context[
            "service"
        ].assign_officer(

            saved_complaint.id,

            ComplaintAssign(

                officer_id=service_context[
                    "other_officer"
                ].id
            ),

            service_context["admin"]
        )


# Test 18

def test_service_rejects_inactive_officer(
    service_context,
    saved_complaint
):

    service_context["officer"].is_active = False

    service_context["db"].commit()

    with pytest.raises(ConflictException):

        assign_complaint(

            service_context,

            saved_complaint
        )


# Test 19

def test_service_citizen_cannot_assign_officer(
    service_context,
    saved_complaint
):

    with pytest.raises(ForbiddenException):

        service_context[
            "service"
        ].assign_officer(

            saved_complaint.id,

            ComplaintAssign(

                officer_id=service_context[
                    "officer"
                ].id
            ),

            service_context["citizen"]
        )


# Test 20

def test_service_officer_listing_scope(
    service_context,
    saved_complaint,
    complaint_payload
):

    assign_complaint(

        service_context,

        saved_complaint
    )

    service = service_context["service"]

    service.create_complaint(

        complaint_payload,

        service_context["other_citizen"]
    )

    result = service.list_complaints(

        ComplaintFilter(),

        service_context["officer"]
    )

    assert result.total == 1

    assert result.items[0].id == saved_complaint.id

    empty = service.list_complaints(

        ComplaintFilter(

            officer_id=service_context[
                "other_officer"
            ].id
        ),

        service_context["officer"]
    )

    assert empty.total == 0

    assert empty.items == []


# ==========================================
# LIFECYCLE TRANSITION TESTS
# ==========================================


# Test 21

def test_service_start_investigation(
    service_context,
    saved_complaint
):

    assign_complaint(

        service_context,

        saved_complaint
    )

    complaint = start_complaint(

        service_context,

        saved_complaint
    )

    assert complaint.status == "in_progress"

    assert complaint.resolved_at is None


# Test 22

def test_service_resolve_complaint(
    service_context,
    saved_complaint
):

    assign_complaint(service_context, saved_complaint)

    start_complaint(service_context, saved_complaint)

    complaint = resolve_complaint(

        service_context,

        saved_complaint
    )

    assert complaint.status == "resolved"

    assert complaint.resolved_at is not None


# Test 23

def test_service_close_resolved_complaint(
    service_context,
    saved_complaint
):

    assign_complaint(service_context, saved_complaint)

    start_complaint(service_context, saved_complaint)

    resolve_complaint(service_context, saved_complaint)

    resolved_at = saved_complaint.resolved_at

    complaint = service_context[
        "service"
    ].update_status(

        saved_complaint.id,

        ComplaintStatusUpdate(

            status="closed",

            remarks="Repair verified successfully."
        ),

        service_context["citizen"]
    )

    assert complaint.status == "closed"

    assert complaint.resolved_at == resolved_at


# Test 24

def test_service_reopen_resolved_complaint(
    service_context,
    saved_complaint
):

    assign_complaint(service_context, saved_complaint)

    start_complaint(service_context, saved_complaint)

    resolve_complaint(service_context, saved_complaint)

    complaint = service_context[
        "service"
    ].update_status(

        saved_complaint.id,

        ComplaintStatusUpdate(

            status="in_progress",

            remarks="The road still requires repairs."
        ),

        service_context["citizen"]
    )

    assert complaint.status == "in_progress"

    assert complaint.resolved_at is None


# Test 25

def test_service_reject_invalid_transition(
    service_context,
    saved_complaint
):

    with pytest.raises(ConflictException):

        service_context[
            "service"
        ].update_status(

            saved_complaint.id,

            ComplaintStatusUpdate(

                status="resolved",

                remarks="Invalid direct resolution."
            ),

            service_context["admin"]
        )

    assert saved_complaint.status == "pending"


# Test 26

def test_service_citizen_cannot_resolve_complaint(
    service_context,
    saved_complaint
):

    assign_complaint(service_context, saved_complaint)

    start_complaint(service_context, saved_complaint)

    with pytest.raises(ForbiddenException):

        service_context[
            "service"
        ].update_status(

            saved_complaint.id,

            ComplaintStatusUpdate(

                status="resolved",

                remarks="Unauthorized resolution."
            ),

            service_context["citizen"]
        )


# Test 27

def test_service_admin_reject_complaint(
    service_context,
    saved_complaint
):

    complaint = service_context[
        "service"
    ].update_status(

        saved_complaint.id,

        ComplaintStatusUpdate(

            status="rejected",

            remarks="Outside municipal jurisdiction."
        ),

        service_context["admin"]
    )

    assert complaint.status == "rejected"

    assert complaint.resolved_at is None


# ==========================================
# PRIORITY UPDATE TESTS
# ==========================================


# Test 28

def test_service_update_priority(
    service_context,
    saved_complaint
):

    complaint = service_context[
        "service"
    ].update_priority(

        saved_complaint.id,

        ComplaintPriorityUpdate(
            priority="high"
        ),

        service_context["admin"]
    )

    assert complaint.priority == "high"


# Test 29

def test_service_citizen_cannot_update_priority(
    service_context,
    saved_complaint
):

    with pytest.raises(ForbiddenException):

        service_context[
            "service"
        ].update_priority(

            saved_complaint.id,

            ComplaintPriorityUpdate(
                priority="critical"
            ),

            service_context["citizen"]
        )


# ==========================================
# ATOMIC TRANSACTION TEST
# ==========================================


# Test 30

def test_service_atomic_creation_rollback(
    service_context,
    complaint_payload,
    test_session_factory
):

    service = service_context["service"]

    repository = service_context["repository"]

    # Simulate a failure during history creation.

    with patch.object(

        repository,

        "add_history",

        side_effect=RuntimeError(
            "Simulated history failure."
        )
    ):

        with pytest.raises(

            RuntimeError,

            match="Simulated history failure"
        ):

            service.create_complaint(

                complaint_payload,

                service_context["citizen"]
            )

    # Verify that nothing was committed.

    with test_session_factory() as db:

        fresh_repository = ComplaintRepository(db)

        assert fresh_repository.count(
            ComplaintFilter()
        ) == 0

        from sqlalchemy import select, func

        from backend.app.models import (
            ComplaintStatusHistory
        )

        history_count = db.scalar(

            select(
                func.count(
                    ComplaintStatusHistory.id
                )
            )
        )

        assert history_count == 0