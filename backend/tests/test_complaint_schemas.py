"""Automated validation tests for complaint schemas."""

from datetime import datetime, timezone

import pytest

from pydantic import ValidationError

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus
)

from backend.app.schemas.complaint import (
    ComplaintCreate,
    ComplaintSummary,
    ComplaintResponse,
    ComplaintAssign,
    ComplaintStatusUpdate,
    ComplaintPriorityUpdate,
    ComplaintHistoryResponse,
    ComplaintListResponse,
    ComplaintFilter
)


# ==========================================
# TEST FIXTURE
# ==========================================


@pytest.fixture
def valid_complaint_payload():

    return {

        "title": "Large pothole on main road",

        "description":
            "A large pothole is causing problems for vehicles.",

        "category": "pothole",

        "address": "Fictional Road, Bengaluru"
    }


# ==========================================
# COMPLAINT CREATION TESTS
# ==========================================


# Test 1

def test_valid_complaint_schema(
    valid_complaint_payload
):

    complaint = ComplaintCreate(
        **valid_complaint_payload
    )

    assert complaint.category == (
        ComplaintCategory.POTHOLE
    )

    assert complaint.latitude is None

    assert complaint.longitude is None


# Test 2

def test_complaint_text_normalization(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "title": "  Large pothole  ",

        "address": "  Fictional Road  "
    }

    complaint = ComplaintCreate(**data)

    assert complaint.title == "Large pothole"

    assert complaint.address == "Fictional Road"


# Test 3

def test_complaint_short_title(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "title": "abc"
    }

    with pytest.raises(ValidationError):

        ComplaintCreate(**data)


# Test 4

def test_complaint_long_title(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "title": "a" * 201
    }

    with pytest.raises(ValidationError):

        ComplaintCreate(**data)


# Test 5

def test_complaint_short_description(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "description": "Too short"
    }

    with pytest.raises(ValidationError):

        ComplaintCreate(**data)


# Test 6

def test_complaint_invalid_category(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "category": "invalid"
    }

    with pytest.raises(ValidationError):

        ComplaintCreate(**data)


# Test 7

def test_complaint_blank_address(
    valid_complaint_payload
):

    data = {

        **valid_complaint_payload,

        "address": "       "
    }

    with pytest.raises(ValidationError):

        ComplaintCreate(**data)


# Test 8

def test_complaint_valid_coordinate_pair(
    valid_complaint_payload
):

    complaint = ComplaintCreate(

        **valid_complaint_payload,

        latitude=12.9716,

        longitude=77.5946
    )

    assert complaint.latitude == pytest.approx(
        12.9716
    )

    assert complaint.longitude == pytest.approx(
        77.5946
    )


# Test 9

def test_complaint_invalid_latitude(
    valid_complaint_payload
):

    with pytest.raises(ValidationError):

        ComplaintCreate(

            **valid_complaint_payload,

            latitude=100,

            longitude=77.5946
        )


# Test 10

def test_complaint_invalid_longitude(
    valid_complaint_payload
):

    with pytest.raises(ValidationError):

        ComplaintCreate(

            **valid_complaint_payload,

            latitude=12.9716,

            longitude=200
        )


# Test 11

def test_complaint_incomplete_coordinates(
    valid_complaint_payload
):

    with pytest.raises(ValidationError):

        ComplaintCreate(

            **valid_complaint_payload,

            latitude=12.9716
        )

    with pytest.raises(ValidationError):

        ComplaintCreate(

            **valid_complaint_payload,

            longitude=77.5946
        )


# Test 12

def test_complaint_non_finite_coordinates(
    valid_complaint_payload
):

    with pytest.raises(ValidationError):

        ComplaintCreate(

            **valid_complaint_payload,

            latitude=float("nan"),

            longitude=77.5946
        )


# Test 13

def test_complaint_unauthorized_fields(
    valid_complaint_payload
):

    forbidden_fields = {

        "citizen_id": 10,

        "department_id": 1,

        "officer_id": 2,

        "status": "resolved",

        "priority": "critical",

        "reference_id": "CIV-TEST"
    }

    for field, value in forbidden_fields.items():

        with pytest.raises(ValidationError):

            ComplaintCreate(

                **valid_complaint_payload,

                **{field: value}
            )


# ==========================================
# OFFICER ASSIGNMENT TESTS
# ==========================================


# Test 14

def test_valid_complaint_assignment():

    assignment = ComplaintAssign(

        officer_id=2,

        remarks="Assigned to road officer."
    )

    assert assignment.officer_id == 2


# Test 15

def test_invalid_assignment_officer_id():

    with pytest.raises(ValidationError):

        ComplaintAssign(
            officer_id=0
        )

    with pytest.raises(ValidationError):

        ComplaintAssign(
            officer_id=-1
        )


# ==========================================
# STATUS UPDATE TESTS
# ==========================================


# Test 16

def test_valid_complaint_status_update():

    update = ComplaintStatusUpdate(

        status="in_progress",

        remarks="  Repair work started.  "
    )

    assert update.status == (
        ComplaintStatus.IN_PROGRESS
    )

    assert update.remarks == (
        "Repair work started."
    )


# Test 17

def test_invalid_complaint_status_update():

    with pytest.raises(ValidationError):

        ComplaintStatusUpdate(

            status="unknown",

            remarks="Invalid status."
        )


# Test 18

def test_status_update_requires_remarks():

    with pytest.raises(ValidationError):

        ComplaintStatusUpdate(
            status="resolved"
        )

    with pytest.raises(ValidationError):

        ComplaintStatusUpdate(

            status="resolved",

            remarks="   "
        )


# ==========================================
# PRIORITY UPDATE TESTS
# ==========================================


# Test 19

def test_complaint_priority_update():

    update = ComplaintPriorityUpdate(
        priority="high"
    )

    assert update.priority == (
        ComplaintPriority.HIGH
    )

    with pytest.raises(ValidationError):

        ComplaintPriorityUpdate(
            priority="urgent"
        )


# ==========================================
# RESPONSE SCHEMA FIXTURE
# ==========================================


@pytest.fixture
def complaint_response_data():

    return {

        "id": 1,

        "reference_id": "CIV-2026-8A7F3B29C410",

        "citizen_id": 3,

        "department_id": 1,

        "officer_id": None,

        "title": "Large pothole",

        "description":
            "A large pothole requires road repairs.",

        "category": "pothole",

        "priority": "medium",

        "status": "pending",

        "address": "Fictional Road, Bengaluru",

        "latitude": None,

        "longitude": None,

        "created_at": datetime(
            2026, 12, 14, 10, 30
        ),

        "updated_at": datetime(
            2026, 12, 14, 10, 30
        ),

        "resolved_at": None
    }


# ==========================================
# RESPONSE SERIALIZATION TESTS
# ==========================================


# Test 20

def test_complaint_response_from_model(
    complaint_response_data
):

    complaint = Complaint(
        **complaint_response_data
    )

    response = ComplaintResponse.model_validate(
        complaint
    )

    assert response.id == 1

    assert response.status == (
        ComplaintStatus.PENDING
    )

    assert response.description == (
        complaint_response_data["description"]
    )

    assert response.created_at.tzinfo == (
        timezone.utc
    )

    assert response.updated_at.tzinfo == (
        timezone.utc
    )

    assert response.resolved_at is None


# Test 21

def test_complaint_summary_fields(
    complaint_response_data
):

    complaint = Complaint(
        **complaint_response_data
    )

    summary = ComplaintSummary.model_validate(
        complaint
    )

    data = summary.model_dump()

    assert data["reference_id"] == (
        complaint_response_data["reference_id"]
    )

    assert "description" not in data

    assert "address" not in data

    assert "latitude" not in data

    assert "longitude" not in data

    assert "password_hash" not in data


# Test 22

def test_complaint_history_response():

    history = ComplaintStatusHistory(

        id=1,

        complaint_id=1,

        changed_by_id=3,

        previous_status=None,

        new_status="pending",

        remarks="Complaint registered.",

        created_at=datetime(
            2026, 12, 14, 10, 30
        )
    )

    response = (
        ComplaintHistoryResponse.model_validate(
            history
        )
    )

    assert response.previous_status is None

    assert response.new_status == (
        ComplaintStatus.PENDING
    )

    assert response.created_at.tzinfo == (
        timezone.utc
    )


# Test 23

def test_complaint_paginated_response(
    complaint_response_data
):

    summary = ComplaintSummary.model_validate(
        complaint_response_data
    )

    response = ComplaintListResponse(

        items=[summary],

        total=1,

        skip=0,

        limit=20
    )

    assert response.total == 1

    assert len(response.items) == 1

    assert response.limit == 20

    with pytest.raises(ValidationError):

        ComplaintListResponse(

            items=[],

            total=-1,

            skip=0,

            limit=20
        )


# ==========================================
# SEARCH AND FILTER TESTS
# ==========================================


# Test 24

def test_complaint_filter_defaults():

    filters = ComplaintFilter()

    assert filters.skip == 0

    assert filters.limit == 20

    assert filters.status is None

    assert filters.category is None

    assert filters.search is None

    custom = ComplaintFilter(

        category="pothole",

        status="pending",

        priority="medium",

        department_id=1,

        search="  road repair  ",

        skip=10,

        limit=50
    )

    assert custom.search == "road repair"

    assert custom.skip == 10

    assert custom.limit == 50


# Test 25

def test_invalid_complaint_filters():

    invalid_filters = [

        {"skip": -1},

        {"limit": 0},

        {"limit": 101},

        {"status": "unknown"},

        {"priority": "invalid"},

        {"department_id": 0},

        {"officer_id": -1},

        {"search": " "},

        {"search": "a"},

        {"unknown_field": "value"}
    ]

    for data in invalid_filters:

        with pytest.raises(ValidationError):

            ComplaintFilter(**data)