"""Authorization and security regression tests for complaints."""

import pytest

from backend.app.core.complaint_permissions import (
    ComplaintPermissions
)

from backend.app.core.exceptions import (
    ForbiddenException,
    ResourceNotFoundException
)

from backend.app.models import (
    Complaint,
    ComplaintStatus,
    User
)

from backend.app.schemas.complaint import (
    ComplaintAssign,
    ComplaintFilter,
    ComplaintPriorityUpdate,
    ComplaintStatusUpdate
)

# Reuse fixtures and lifecycle helpers from Step 8.

from backend.tests.test_complaint_service import (
    service_context,
    complaint_payload,
    saved_complaint,
    assign_complaint,
    start_complaint,
    resolve_complaint
)


# ==========================================
# UNIT TEST HELPERS
# ==========================================


def make_actor(
    role,
    user_id,
    department_id=None,
    is_active=True
):

    """Construct a fictional user for policy testing."""

    return User(
        id=user_id,
        role=role,
        department_id=department_id,
        is_active=is_active
    )


def make_complaint(status="assigned"):

    """Construct a fictional complaint for policy testing."""

    return Complaint(
        id=101,
        citizen_id=3,
        department_id=1,
        officer_id=7,
        status=status
    )


# ==========================================
# RESOURCE ACCESS POLICY TESTS
# ==========================================


# Tests 1-6

@pytest.mark.parametrize(
    "role,user_id,department_id,expected",
    [
        ("admin", 1, None, True),
        ("citizen", 3, None, True),
        ("citizen", 4, None, False),
        ("officer", 7, 1, True),
        ("officer", 8, 1, False),
        ("officer", 7, 2, False)
    ]
)
def test_complaint_access_policy(
    role,
    user_id,
    department_id,
    expected
):

    actor = make_actor(
        role,
        user_id,
        department_id
    )

    complaint = make_complaint()

    assert ComplaintPermissions.can_access(
        complaint,
        actor
    ) is expected

    if expected:

        ComplaintPermissions.ensure_access(
            complaint,
            actor
        )

    else:

        with pytest.raises(ResourceNotFoundException):

            ComplaintPermissions.ensure_access(
                complaint,
                actor
            )


# ==========================================
# INACTIVE ACCOUNT TESTS
# ==========================================


# Tests 7-9

@pytest.mark.parametrize(
    "role,user_id,department_id",
    [
        ("admin", 1, None),
        ("citizen", 3, None),
        ("officer", 7, 1)
    ]
)
def test_inactive_account_access_denied(
    role,
    user_id,
    department_id
):

    actor = make_actor(
        role,
        user_id,
        department_id,
        is_active=False
    )

    with pytest.raises(ForbiddenException):

        ComplaintPermissions.ensure_access(
            make_complaint(),
            actor
        )


# ==========================================
# INVALID ACCOUNT CONTEXT TESTS
# ==========================================


# Test 10

def test_unknown_role_denied():

    actor = make_actor(
        "unknown",
        10
    )

    with pytest.raises(ForbiddenException):

        ComplaintPermissions.require_active_user(
            actor
        )


# Test 11

def test_missing_user_identity_denied():

    actor = make_actor(
        "citizen",
        None
    )

    with pytest.raises(ForbiddenException):

        ComplaintPermissions.require_active_user(
            actor
        )


# Test 12

def test_officer_without_department_denied():

    actor = make_actor(
        "officer",
        7,
        department_id=None
    )

    with pytest.raises(ForbiddenException):

        ComplaintPermissions.require_active_user(
            actor
        )


# ==========================================
# STATUS AUTHORIZATION POLICY TESTS
# ==========================================


# Tests 13-20

@pytest.mark.parametrize(
    "role,user_id,department_id,current_status,"
    "new_status,allowed",
    [
        (
            "admin", 1, None,
            "resolved", "in_progress", True
        ),
        (
            "citizen", 3, None,
            "resolved", "in_progress", True
        ),
        (
            "citizen", 3, None,
            "resolved", "closed", True
        ),
        (
            "officer", 7, 1,
            "resolved", "in_progress", False
        ),
        (
            "officer", 7, 1,
            "in_progress", "resolved", True
        ),
        (
            "citizen", 3, None,
            "in_progress", "resolved", False
        ),
        (
            "admin", 1, None,
            "resolved", "closed", False
        ),
        (
            "officer", 7, 1,
            "assigned", "rejected", False
        )
    ]
)
def test_status_authorization_policy(
    role,
    user_id,
    department_id,
    current_status,
    new_status,
    allowed
):

    actor = make_actor(
        role,
        user_id,
        department_id
    )

    complaint = make_complaint(
        status=current_status
    )

    target_status = ComplaintStatus(
        new_status
    )

    if allowed:

        ComplaintPermissions.authorize_status_change(
            complaint,
            actor,
            target_status
        )

    else:

        with pytest.raises(ForbiddenException):

            ComplaintPermissions.authorize_status_change(
                complaint,
                actor,
                target_status
            )


# ==========================================
# SERVICE SECURITY INTEGRATION TESTS
# ==========================================


# Tests 21-23

@pytest.mark.parametrize(
    "operation",
    [
        "get_complaint",
        "get_by_reference",
        "get_complaint_history"
    ]
)
def test_other_citizen_resource_access_denied(
    service_context,
    saved_complaint,
    operation
):

    service = service_context["service"]

    actor = service_context["other_citizen"]

    if operation == "get_by_reference":

        identifier = saved_complaint.reference_id

    else:

        identifier = saved_complaint.id

    method = getattr(
        service,
        operation
    )

    with pytest.raises(ResourceNotFoundException):

        method(
            identifier,
            actor
        )


# Test 24

def test_unassigned_officer_cannot_access(
    service_context,
    saved_complaint
):

    service = service_context["service"]

    officer = service_context["officer"]

    # Complaint is still pending and unassigned.

    with pytest.raises(ResourceNotFoundException):

        service.get_complaint(
            saved_complaint.id,
            officer
        )

    result = service.list_complaints(
        ComplaintFilter(),
        officer
    )

    assert result.items == []

    assert result.total == 0


# Test 25

def test_officer_department_change_revokes_access(
    service_context,
    saved_complaint
):

    service = service_context["service"]

    officer = service_context["officer"]

    assign_complaint(
        service_context,
        saved_complaint
    )

    # Verify access before the department changes.

    assert service.get_complaint(
        saved_complaint.id,
        officer
    ).id == saved_complaint.id

    # Simulate a persisted officer department transfer.

    officer.department_id = (
        service_context["electrical"].id
    )

    service_context["db"].commit()

    # Old complaint is no longer accessible.

    with pytest.raises(ResourceNotFoundException):

        service.get_complaint(
            saved_complaint.id,
            officer
        )

    with pytest.raises(ResourceNotFoundException):

        service.get_by_reference(
            saved_complaint.reference_id,
            officer
        )

    with pytest.raises(ResourceNotFoundException):

        service.get_complaint_history(
            saved_complaint.id,
            officer
        )

    result = service.list_complaints(
        ComplaintFilter(),
        officer
    )

    assert result.items == []

    assert result.total == 0


# Tests 26-27

@pytest.mark.parametrize(
    "operation",
    [
        "assign_officer",
        "update_priority"
    ]
)
def test_officer_admin_operations_denied(
    service_context,
    saved_complaint,
    operation
):

    service = service_context["service"]

    officer = service_context["officer"]

    # Give the officer legitimate resource access first.

    assign_complaint(
        service_context,
        saved_complaint
    )

    if operation == "assign_officer":

        data = ComplaintAssign(
            officer_id=officer.id
        )

    else:

        data = ComplaintPriorityUpdate(
            priority="critical"
        )

    method = getattr(
        service,
        operation
    )

    with pytest.raises(ForbiddenException):

        method(
            saved_complaint.id,
            data,
            officer
        )

    # Verify that denied operations did not change state.

    assert saved_complaint.status == "assigned"

    assert saved_complaint.priority == "medium"

    history = service.get_complaint_history(
        saved_complaint.id,
        service_context["admin"]
    )

    assert len(history) == 2


# Test 28

def test_officer_cannot_reopen_resolved_complaint(
    service_context,
    saved_complaint
):

    service = service_context["service"]

    assign_complaint(
        service_context,
        saved_complaint
    )

    start_complaint(
        service_context,
        saved_complaint
    )

    resolve_complaint(
        service_context,
        saved_complaint
    )

    resolution_timestamp = (
        saved_complaint.resolved_at
    )

    with pytest.raises(ForbiddenException):

        service.update_status(
            saved_complaint.id,
            ComplaintStatusUpdate(
                status="in_progress",
                remarks="Unauthorized reopening attempt."
            ),
            service_context["officer"]
        )

    # Verify database state and history remain unchanged.

    service_context["db"].refresh(
        saved_complaint
    )

    assert saved_complaint.status == "resolved"

    assert saved_complaint.resolved_at == (
        resolution_timestamp
    )

    history = service.get_complaint_history(
        saved_complaint.id,
        service_context["admin"]
    )

    assert len(history) == 4

    assert history[-1].new_status == "resolved"


# Test 29

def test_other_citizen_cannot_close_complaint(
    service_context,
    saved_complaint
):

    service = service_context["service"]

    assign_complaint(
        service_context,
        saved_complaint
    )

    start_complaint(
        service_context,
        saved_complaint
    )

    resolve_complaint(
        service_context,
        saved_complaint
    )

    with pytest.raises(ResourceNotFoundException):

        service.update_status(
            saved_complaint.id,
            ComplaintStatusUpdate(
                status="closed",
                remarks="Unauthorized closure attempt."
            ),
            service_context["other_citizen"]
        )

    assert saved_complaint.status == "resolved"

    history = service.get_complaint_history(
        saved_complaint.id,
        service_context["admin"]
    )

    assert len(history) == 4


# Test 30

def test_conflicting_department_filter_denied(
    service_context,
    saved_complaint
):

    service = service_context["service"]

    assign_complaint(
        service_context,
        saved_complaint
    )

    officer = service_context["officer"]

    # Attempt to list complaints from another department.

    filters = ComplaintFilter(
        department_id=service_context["electrical"].id,
        skip=0,
        limit=20
    )

    result = service.list_complaints(
        filters,
        officer
    )

    assert result.items == []

    assert result.total == 0

    assert result.skip == 0

    assert result.limit == 20