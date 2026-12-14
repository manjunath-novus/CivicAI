"""Automated tests for complaint department assignment."""

from unittest.mock import create_autospec

import pytest

from backend.app.core.exceptions import CivicAIException

from backend.app.interfaces import IDepartmentRepository

from backend.app.models import (
    ComplaintCategory,
    ComplaintPriority,
    Department
)

from backend.app.repositories import DepartmentRepository

from backend.app.services.assignment_service import (
    AssignmentService,
    CATEGORY_DEPARTMENT_MAP
)


# ==========================================
# EXPECTED DEPARTMENT MAPPING
# ==========================================


EXPECTED_MAPPINGS = [

    (
        ComplaintCategory.POTHOLE,
        "Road Maintenance"
    ),

    (
        ComplaintCategory.GARBAGE,
        "Solid Waste Management"
    ),

    (
        ComplaintCategory.STREETLIGHT,
        "Electrical"
    ),

    (
        ComplaintCategory.WATER_SUPPLY,
        "Water Supply"
    ),

    (
        ComplaintCategory.DRAINAGE,
        "Drainage"
    ),

    (
        ComplaintCategory.SANITATION,
        "Health and Sanitation"
    ),

    (
        ComplaintCategory.PUBLIC_PROPERTY,
        "Public Works"
    ),

    (
        ComplaintCategory.OTHER,
        "General Administration"
    )
]


# ==========================================
# TEST FIXTURES
# ==========================================


@pytest.fixture
def department_repository():

    """Create a mock department repository."""

    return create_autospec(

        IDepartmentRepository,

        instance=True,

        spec_set=True
    )


@pytest.fixture
def assignment_service(
    department_repository
):

    """Create assignment service using mock repository."""

    return AssignmentService(
        department_repository
    )


# ==========================================
# CATEGORY MAPPING TESTS
# ==========================================


# Tests 1-8

@pytest.mark.parametrize(

    "category,expected_department",

    EXPECTED_MAPPINGS
)
def test_category_department_mapping(
    assignment_service,
    category,
    expected_department
):

    result = assignment_service.get_department_name(
        category
    )

    assert result == expected_department


# Test 9

def test_all_categories_are_mapped():

    assert set(CATEGORY_DEPARTMENT_MAP) == (
        set(ComplaintCategory)
    )

    assert len(CATEGORY_DEPARTMENT_MAP) == 8


# Test 10

def test_department_mapping_is_read_only():

    with pytest.raises(TypeError):

        CATEGORY_DEPARTMENT_MAP[
            ComplaintCategory.POTHOLE
        ] = "Incorrect Department"


# ==========================================
# DEPARTMENT RESOLUTION TESTS
# ==========================================


# Test 11

def test_resolve_active_department(
    assignment_service,
    department_repository
):

    department = Department(

        id=42,

        name="Road Maintenance",

        description="Road maintenance services",

        is_active=True
    )

    department_repository.get_by_name.return_value = (
        department
    )

    result = assignment_service.resolve_department(

        ComplaintCategory.POTHOLE
    )

    assert result is department

    assert result.id == 42

    assert result.is_active is True

    department_repository.get_by_name.assert_called_once_with(

        "Road Maintenance"
    )


# Test 12

def test_resolve_dynamic_department_id(
    assignment_service,
    department_repository
):

    department_repository.get_by_name.return_value = (
        Department(

            id=75,

            name="Electrical",

            description="Streetlight maintenance",

            is_active=True
        )
    )

    result = assignment_service.resolve_department_id(

        ComplaintCategory.STREETLIGHT
    )

    assert result == 75

    department_repository.get_by_name.assert_called_once_with(

        "Electrical"
    )


# Test 13

def test_missing_department_rejected(
    assignment_service,
    department_repository
):

    department_repository.get_by_name.return_value = None

    with pytest.raises(CivicAIException) as error:

        assignment_service.resolve_department(

            ComplaintCategory.POTHOLE
        )

    assert error.value.status_code == 503

    assert error.value.error_code == (
        "DEPARTMENT_UNAVAILABLE"
    )


# Test 14

def test_inactive_department_rejected(
    assignment_service,
    department_repository
):

    department_repository.get_by_name.return_value = (
        Department(

            id=5,

            name="Drainage",

            description="Drainage services",

            is_active=False
        )
    )

    with pytest.raises(CivicAIException) as error:

        assignment_service.resolve_department(

            ComplaintCategory.DRAINAGE
        )

    assert error.value.status_code == 503

    assert error.value.error_code == (
        "DEPARTMENT_INACTIVE"
    )


# Test 15

def test_other_category_routes_to_general_administration(
    assignment_service,
    department_repository
):

    department_repository.get_by_name.return_value = (
        Department(

            id=80,

            name="General Administration",

            description="Other municipal services",

            is_active=True
        )
    )

    result = assignment_service.resolve_department(

        ComplaintCategory.OTHER
    )

    assert result.name == "General Administration"

    department_repository.get_by_name.assert_called_once_with(

        "General Administration"
    )


# ==========================================
# CATEGORY VALIDATION TESTS
# ==========================================


# Test 16

def test_invalid_category_rejected(
    assignment_service,
    department_repository
):

    with pytest.raises(CivicAIException) as error:

        assignment_service.resolve_department(

            "invalid-category"
        )

    assert error.value.status_code == 400

    assert error.value.error_code == (
        "INVALID_COMPLAINT_CATEGORY"
    )

    department_repository.get_by_name.assert_not_called()


# Test 17

def test_missing_department_does_not_fallback(
    assignment_service,
    department_repository
):

    department_repository.get_by_name.return_value = None

    with pytest.raises(CivicAIException):

        assignment_service.resolve_department(

            ComplaintCategory.WATER_SUPPLY
        )

    department_repository.get_by_name.assert_called_once_with(

        "Water Supply"
    )


# ==========================================
# PRIORITY ASSIGNMENT TESTS
# ==========================================


# Test 18

def test_default_priority_for_all_categories(
    assignment_service,
    department_repository
):

    for category in ComplaintCategory:

        priority = (
            assignment_service.determine_initial_priority(
                category
            )
        )

        assert priority == ComplaintPriority.MEDIUM

    # Priority assignment should not query the database.

    department_repository.get_by_name.assert_not_called()


# Test 19

def test_invalid_category_priority_rejected(
    assignment_service
):

    with pytest.raises(CivicAIException) as error:

        assignment_service.determine_initial_priority(

            "invalid-category"
        )

    assert error.value.status_code == 400

    assert error.value.error_code == (
        "INVALID_COMPLAINT_CATEGORY"
    )


# ==========================================
# REAL REPOSITORY INTEGRATION TEST
# ==========================================


# Test 20

def test_assignment_with_real_repository(
    test_session_factory
):

    """Verify routing against an isolated SQLite database."""

    with test_session_factory() as db:

        repository = DepartmentRepository(db)

        service = AssignmentService(repository)

        road_department = service.resolve_department(

            ComplaintCategory.POTHOLE
        )

        assert road_department.name == (
            "Road Maintenance"
        )

        assert road_department.is_active is True

        # Create a department with a dynamically generated ID.

        electrical = Department(

            name="Electrical",

            description="Streetlight maintenance",

            is_active=True
        )

        db.add(electrical)

        db.commit()

        db.refresh(electrical)

        department_id = service.resolve_department_id(

            ComplaintCategory.STREETLIGHT
        )

        assert department_id == electrical.id

        # Deactivate the department.

        electrical.is_active = False

        db.commit()

        with pytest.raises(CivicAIException) as error:

            service.resolve_department(

                ComplaintCategory.STREETLIGHT
            )

        assert error.value.status_code == 503

        assert error.value.error_code == (
            "DEPARTMENT_INACTIVE"
        )