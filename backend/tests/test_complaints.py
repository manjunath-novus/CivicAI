"""Automated tests for CivicAI complaint management."""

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