"""Automated tests for CivicAI complaint management."""
from datetime import datetime, timezone

from backend.app.models import ComplaintStatusHistory
import re

import pytest

from sqlalchemy.exc import IntegrityError

from backend.app.models import (
    Complaint,
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus
)

from backend.app.repositories import UserRepository

from backend.app.utils import generate_complaint_reference


# ==========================================
# COMPLAINT FIXTURE
# ==========================================


@pytest.fixture
def complaint_data(
    auth_client,
    citizen_data,
    test_session_factory
):

    """Prepare valid complaint information."""

    response = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert response.status_code == 201

    with test_session_factory() as db:

        citizen = UserRepository(db).get_by_email(

            citizen_data["email"]
        )

        assert citizen is not None

        citizen_id = citizen.id

    return {

        "citizen_id": citizen_id,

        "department_id": 1,

        "title": "Large pothole on residential road",

        "description":
            "A large pothole requires municipal road repairs.",

        "category": ComplaintCategory.POTHOLE.value,

        "address": "Fictional Road, Bengaluru"
    }


# ==========================================
# REFERENCE GENERATOR TESTS
# ==========================================


# Test 1

def test_complaint_reference_format():

    reference = generate_complaint_reference()

    assert re.fullmatch(

        r"CIV-[0-9]{4}-[A-F0-9]{12}",

        reference

    ) is not None


# Test 2

def test_complaint_reference_uniqueness():

    references = {

        generate_complaint_reference()

        for _ in range(1000)
    }

    assert len(references) == 1000


# ==========================================
# ENUM TESTS
# ==========================================


# Test 3

def test_complaint_enums():

    assert len(ComplaintCategory) == 8

    assert len(ComplaintPriority) == 4

    assert len(ComplaintStatus) == 6

    assert ComplaintCategory.POTHOLE.value == "pothole"

    assert ComplaintPriority.MEDIUM.value == "medium"

    assert ComplaintStatus.PENDING.value == "pending"


# ==========================================
# COMPLAINT DATABASE MODEL TESTS
# ==========================================


# Test 4

def test_create_complaint_model(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        complaint = Complaint(
            **complaint_data
        )

        db.add(complaint)

        db.commit()

        db.refresh(complaint)

        assert complaint.id is not None

        assert complaint.reference_id.startswith(
            "CIV-"
        )

        assert complaint.status == "pending"

        assert complaint.priority == "medium"

        assert complaint.officer_id is None

        assert complaint.resolved_at is None

        assert complaint.created_at is not None

        assert complaint.updated_at is not None

        assert complaint.citizen.role == "citizen"

        assert complaint.department.name == (
            "Road Maintenance"
        )


# Test 5

def test_complaint_with_coordinates(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        complaint = Complaint(

            **complaint_data,

            latitude=12.9716,

            longitude=77.5946
        )

        db.add(complaint)

        db.commit()

        db.refresh(complaint)

        assert complaint.latitude == pytest.approx(
            12.9716
        )

        assert complaint.longitude == pytest.approx(
            77.5946
        )


# Test 6

def test_invalid_complaint_category(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        data = {

            **complaint_data,

            "category": "invalid-category"
        }

        complaint = Complaint(
            **data
        )

        db.add(complaint)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 7

def test_invalid_complaint_coordinates(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        complaint = Complaint(

            **complaint_data,

            latitude=100.0,

            longitude=77.5946
        )

        db.add(complaint)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 8

def test_duplicate_complaint_reference(
    test_session_factory,
    complaint_data
):

    reference = generate_complaint_reference()

    with test_session_factory() as db:

        first = Complaint(

            **complaint_data,

            reference_id=reference
        )

        db.add(first)

        db.commit()

        second = Complaint(

            **complaint_data,

            reference_id=reference
        )

        db.add(second)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 9

def test_assigned_complaint_requires_officer(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        complaint = Complaint(

            **complaint_data,

            status=ComplaintStatus.ASSIGNED.value,

            officer_id=None
        )

        db.add(complaint)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()

    # ==========================================
# STATUS HISTORY TEST FIXTURE
# ==========================================


@pytest.fixture
def saved_complaint_id(
    test_session_factory,
    complaint_data
):

    """Create a complaint for status history testing."""

    with test_session_factory() as db:

        complaint = Complaint(
            **complaint_data
        )

        db.add(complaint)

        db.commit()

        return complaint.id


# ==========================================
# STATUS HISTORY MODEL TESTS
# ==========================================


# Test 10

def test_create_initial_status_history(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status=None,

            new_status=ComplaintStatus.PENDING.value,

            remarks="Complaint registered successfully."
        )

        db.add(history)

        db.commit()

        db.refresh(history)

        assert history.id is not None

        assert history.previous_status is None

        assert history.new_status == "pending"

        assert history.created_at is not None


# Test 11

def test_status_history_relationship(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            new_status="pending",

            remarks="Initial complaint."
        )

        db.add(history)

        db.commit()

        assert history.complaint.id == saved_complaint_id

        assert history.changed_by.role == "citizen"

        complaint = db.get(
            Complaint,
            saved_complaint_id
        )

        assert len(complaint.status_history) == 1

        assert complaint.status_history[0].id == history.id


# Test 12

def test_multiple_status_history_records(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        initial = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status=None,

            new_status="pending"
        )

        db.add(initial)

        db.flush()

        rejection = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=1,

            previous_status="pending",

            new_status="rejected",

            remarks="Outside municipal jurisdiction."
        )

        complaint = db.get(
            Complaint,
            saved_complaint_id
        )

        complaint.status = "rejected"

        db.add(rejection)

        db.commit()

        db.refresh(complaint)

        assert len(complaint.status_history) == 2

        assert complaint.status_history[0].new_status == (
            "pending"
        )

        assert complaint.status_history[1].new_status == (
            "rejected"
        )

        assert complaint.status_history[1].changed_by.role == (
            "admin"
        )

        assert complaint.status == "rejected"


# Test 13

def test_invalid_previous_status(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status="invalid-status",

            new_status="assigned"
        )

        db.add(history)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 14

def test_invalid_new_status(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status="pending",

            new_status="invalid-status"
        )

        db.add(history)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 15

def test_unchanged_status_rejected(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status="pending",

            new_status="pending"
        )

        db.add(history)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 16

def test_invalid_initial_status(
    test_session_factory,
    saved_complaint_id,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=saved_complaint_id,

            changed_by_id=complaint_data["citizen_id"],

            previous_status=None,

            new_status="resolved"
        )

        db.add(history)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()


# Test 17

def test_history_invalid_complaint_foreign_key(
    test_session_factory,
    complaint_data
):

    with test_session_factory() as db:

        history = ComplaintStatusHistory(

            complaint_id=999999,

            changed_by_id=complaint_data["citizen_id"],

            previous_status=None,

            new_status="pending",

            created_at=datetime.now(timezone.utc)
        )

        db.add(history)

        with pytest.raises(IntegrityError):

            db.commit()

        db.rollback()