"""Automated tests for the complaint repository."""

from datetime import datetime, timezone
from inspect import isabstract

import pytest

from sqlalchemy.exc import IntegrityError

from backend.app.core.security import hash_password

from backend.app.interfaces import IComplaintRepository

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    Department,
    User
)

from backend.app.repositories import ComplaintRepository

from backend.app.schemas.complaint import ComplaintFilter


# ==========================================
# REPOSITORY FIXTURE
# ==========================================


@pytest.fixture
def repository(test_session_factory):

    """Provide a repository using an isolated database session."""

    with test_session_factory() as db:

        yield ComplaintRepository(db)


# ==========================================
# TEST DATA FIXTURE
# ==========================================


@pytest.fixture
def repository_data(repository):

    """Create fictional users, departments and complaints."""

    db = repository.db

    password_hash = hash_password(
        "RepositoryTest#2026"
    )

    # Create an additional municipal department.

    electrical = Department(

        name="Electrical",

        description="Streetlight maintenance",

        is_active=True
    )

    db.add(electrical)

    db.flush()

    # Create two fictional citizens.

    citizen_one = User(

        name="Repository Citizen One",

        email="repo_citizen1@example.com",

        phone="9876500001",

        password_hash=password_hash,

        role="citizen",

        is_active=True
    )

    citizen_two = User(

        name="Repository Citizen Two",

        email="repo_citizen2@example.com",

        phone="9876500002",

        password_hash=password_hash,

        role="citizen",

        is_active=True
    )

    # Create two fictional municipal officers.

    officer_one = User(

        name="Road Officer",

        email="repo_officer1@example.com",

        phone="9876500003",

        password_hash=password_hash,

        role="officer",

        department_id=1,

        is_active=True
    )

    officer_two = User(

        name="Electrical Officer",

        email="repo_officer2@example.com",

        phone="9876500004",

        password_hash=password_hash,

        role="officer",

        department_id=electrical.id,

        is_active=True
    )

    db.add_all([

        citizen_one,

        citizen_two,

        officer_one,

        officer_two
    ])

    db.flush()

    timestamp = datetime(
        2026, 12, 14, 10, 30,
        tzinfo=timezone.utc
    )

    # Complaint 1: Pending road complaint.

    complaint_one = repository.create(

        Complaint(

            citizen_id=citizen_one.id,

            department_id=1,

            title="Large road pothole",

            description="Road surface requires repairs.",

            category="pothole",

            priority="medium",

            status="pending",

            address="Fictional Main Road",

            created_at=timestamp
        )
    )

    # Complaint 2: Assigned road complaint.

    complaint_two = repository.create(

        Complaint(

            citizen_id=citizen_two.id,

            department_id=1,

            officer_id=officer_one.id,

            title="Damaged road surface",

            description="Road damage causing traffic problems.",

            category="pothole",

            priority="high",

            status="assigned",

            address="Fictional Cross Road",

            created_at=timestamp
        )
    )

    # Complaint 3: Electrical complaint in progress.

    complaint_three = repository.create(

        Complaint(

            citizen_id=citizen_one.id,

            department_id=electrical.id,

            officer_id=officer_two.id,

            title="Broken streetlight",

            description="Streetlight is not functioning.",

            category="streetlight",

            priority="low",

            status="in_progress",

            address="Fictional Residential Street",

            created_at=timestamp
        )
    )

    repository.commit()

    return {

        "citizen_one": citizen_one,

        "citizen_two": citizen_two,

        "officer_one": officer_one,

        "officer_two": officer_two,

        "electrical": electrical,

        "complaint_one": complaint_one,

        "complaint_two": complaint_two,

        "complaint_three": complaint_three
    }


# ==========================================
# HELPER FUNCTION
# ==========================================


def new_complaint(repository_data):

    """Build an additional unsaved complaint."""

    return Complaint(

        citizen_id=repository_data["citizen_one"].id,

        department_id=1,

        title="Additional road complaint",

        description="Another road requires maintenance.",

        category="pothole",

        address="Fictional Test Road"
    )


# ==========================================
# REPOSITORY IMPLEMENTATION TESTS
# ==========================================


# Test 1

def test_repository_implements_interface(
    repository
):

    assert isinstance(

        repository,

        IComplaintRepository
    )

    assert not isabstract(ComplaintRepository)


# Test 2

def test_repository_create_complaint(
    repository,
    repository_data
):

    complaint = repository.create(

        new_complaint(repository_data)
    )

    assert complaint.id is not None

    assert complaint.reference_id.startswith("CIV-")

    assert complaint.status == "pending"

    assert complaint.priority == "medium"

    repository.commit()

    assert repository.get_by_id(

        complaint.id

    ) is not None


# ==========================================
# COMPLAINT RETRIEVAL TESTS
# ==========================================


# Test 3

def test_repository_get_by_id(
    repository,
    repository_data
):

    expected = repository_data["complaint_one"]

    result = repository.get_by_id(
        expected.id
    )

    assert result is not None

    assert result.id == expected.id

    assert result.title == expected.title


# Test 4

def test_repository_get_by_reference(
    repository,
    repository_data
):

    expected = repository_data["complaint_one"]

    reference = (
        f"  {expected.reference_id.lower()}  "
    )

    result = repository.get_by_reference(
        reference
    )

    assert result is not None

    assert result.id == expected.id


# Test 5

def test_repository_missing_complaint(
    repository
):

    assert repository.get_by_id(
        999999
    ) is None

    assert repository.get_by_reference(
        "CIV-NOT-FOUND"
    ) is None


# ==========================================
# LISTING AND FILTERING TESTS
# ==========================================


# Test 6

def test_repository_get_all_ordered(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter()
    )

    assert len(complaints) == 3

    expected_ids = [

        repository_data["complaint_three"].id,

        repository_data["complaint_two"].id,

        repository_data["complaint_one"].id
    ]

    assert [

        complaint.id

        for complaint in complaints

    ] == expected_ids


# Test 7

def test_repository_filter_by_category(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter(
            category="pothole"
        )
    )

    assert len(complaints) == 2

    assert all(

        complaint.category == "pothole"

        for complaint in complaints
    )


# Test 8

def test_repository_filter_by_priority(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter(
            priority="high"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].id == (
        repository_data["complaint_two"].id
    )


# Test 9

def test_repository_filter_by_status(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter(
            status="pending"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].status == "pending"


# Test 10

def test_repository_filter_by_department(
    repository,
    repository_data
):

    department_id = (
        repository_data["electrical"].id
    )

    complaints = repository.get_all(

        ComplaintFilter(
            department_id=department_id
        )
    )

    assert len(complaints) == 1

    assert complaints[0].category == "streetlight"


# Test 11

def test_repository_filter_by_officer(
    repository,
    repository_data
):

    officer_id = (
        repository_data["officer_one"].id
    )

    complaints = repository.get_all(

        ComplaintFilter(
            officer_id=officer_id
        )
    )

    assert len(complaints) == 1

    assert complaints[0].officer_id == officer_id


# ==========================================
# SEARCH TESTS
# ==========================================


# Test 12

def test_repository_case_insensitive_search(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter(
            search="POTHOLE"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].id == (
        repository_data["complaint_one"].id
    )

    # Description search.

    complaints = repository.get_all(

        ComplaintFilter(
            search="TRAFFIC PROBLEMS"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].id == (
        repository_data["complaint_two"].id
    )

    # Address search.

    complaints = repository.get_all(

        ComplaintFilter(
            search="RESIDENTIAL STREET"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].id == (
        repository_data["complaint_three"].id
    )


# Test 13

def test_repository_search_escapes_wildcards(
    repository,
    repository_data
):

    complaints = repository.get_all(

        ComplaintFilter(
            search="%%"
        )
    )

    assert complaints == []

    complaints = repository.get_all(

        ComplaintFilter(
            search="__"
        )
    )

    assert complaints == []


# ==========================================
# PAGINATION TESTS
# ==========================================


# Test 14

def test_repository_pagination(
    repository,
    repository_data
):

    first_page = repository.get_all(

        ComplaintFilter(

            skip=0,

            limit=2
        )
    )

    second_page = repository.get_all(

        ComplaintFilter(

            skip=2,

            limit=2
        )
    )

    assert len(first_page) == 2

    assert len(second_page) == 1

    assert first_page[0].id == (
        repository_data["complaint_three"].id
    )

    assert second_page[0].id == (
        repository_data["complaint_one"].id
    )

    assert not (

        {c.id for c in first_page}

        &

        {c.id for c in second_page}
    )


# ==========================================
# OWNERSHIP SCOPE TESTS
# ==========================================


# Test 15

def test_repository_citizen_scope(
    repository,
    repository_data
):

    citizen_id = (
        repository_data["citizen_one"].id
    )

    complaints = repository.get_by_citizen(

        citizen_id,

        ComplaintFilter()
    )

    assert len(complaints) == 2

    assert all(

        complaint.citizen_id == citizen_id

        for complaint in complaints
    )

    # Apply ownership scope together with category filter.

    complaints = repository.get_by_citizen(

        citizen_id,

        ComplaintFilter(
            category="pothole"
        )
    )

    assert len(complaints) == 1

    assert complaints[0].id == (
        repository_data["complaint_one"].id
    )


# Test 16

def test_repository_officer_scope(
    repository,
    repository_data
):

    officer_one_id = (
        repository_data["officer_one"].id
    )

    officer_two_id = (
        repository_data["officer_two"].id
    )

    complaints = repository.get_by_officer(

        officer_one_id,

        ComplaintFilter()
    )

    assert len(complaints) == 1

    assert complaints[0].officer_id == (
        officer_one_id
    )

    # A conflicting filter cannot override officer scope.

    complaints = repository.get_by_officer(

        officer_one_id,

        ComplaintFilter(
            officer_id=officer_two_id
        )
    )

    assert complaints == []


# ==========================================
# COUNT TESTS
# ==========================================


# Test 17

def test_repository_count_with_filters_and_scope(
    repository,
    repository_data
):

    # Count must ignore pagination.

    assert repository.count(

        ComplaintFilter(

            skip=10,

            limit=1
        )

    ) == 3

    assert repository.count(

        ComplaintFilter(
            category="pothole"
        )

    ) == 2

    assert repository.count(

        ComplaintFilter(),

        citizen_id=repository_data[
            "citizen_one"
        ].id

    ) == 2

    assert repository.count(

        ComplaintFilter(),

        officer_id=repository_data[
            "officer_one"
        ].id

    ) == 1

    # Combined filters and ownership scope.

    assert repository.count(

        ComplaintFilter(
            category="pothole"
        ),

        citizen_id=repository_data[
            "citizen_one"
        ].id

    ) == 1

    assert repository.count(

        ComplaintFilter(

            officer_id=repository_data[
                "officer_two"
            ].id
        ),

        officer_id=repository_data[
            "officer_one"
        ].id

    ) == 0


# ==========================================
# UPDATE TESTS
# ==========================================


# Test 18

def test_repository_update_complaint(
    repository,
    repository_data,
    test_session_factory
):

    complaint = repository_data["complaint_one"]

    complaint_id = complaint.id

    complaint.priority = "high"

    result = repository.update(complaint)

    assert result.priority == "high"

    repository.commit()

    # Verify persisted changes from a fresh session.

    with test_session_factory() as db:

        saved = db.get(
            Complaint,
            complaint_id
        )

        assert saved is not None

        assert saved.priority == "high"


# ==========================================
# STATUS HISTORY TESTS
# ==========================================


# Test 19

def test_repository_status_history(
    repository,
    repository_data,
    test_session_factory
):

    complaint = repository_data["complaint_one"]

    complaint_id = complaint.id

    timestamp = datetime(

        2026, 12, 14, 12, 0,

        tzinfo=timezone.utc
    )

    initial = repository.add_history(

        ComplaintStatusHistory(

            complaint_id=complaint_id,

            changed_by_id=repository_data[
                "citizen_one"
            ].id,

            previous_status=None,

            new_status="pending",

            remarks="Complaint registered.",

            created_at=timestamp
        )
    )

    complaint.status = "rejected"

    repository.update(complaint)

    rejected = repository.add_history(

        ComplaintStatusHistory(

            complaint_id=complaint_id,

            changed_by_id=1,

            previous_status="pending",

            new_status="rejected",

            remarks="Outside municipal jurisdiction.",

            created_at=timestamp
        )
    )

    initial_id = initial.id

    rejected_id = rejected.id

    repository.commit()

    # Verify history using a separate database session.

    with test_session_factory() as db:

        fresh_repository = ComplaintRepository(db)

        history = fresh_repository.get_history(
            complaint_id
        )

        assert len(history) == 2

        assert history[0].id == initial_id

        assert history[1].id == rejected_id

        assert history[0].new_status == "pending"

        assert history[1].new_status == "rejected"

        assert fresh_repository.get_by_id(
            complaint_id
        ).status == "rejected"

        # No history belonging to another complaint is returned.

        assert fresh_repository.get_history(

            repository_data["complaint_two"].id

        ) == []


# ==========================================
# TRANSACTION AND ROLLBACK TESTS
# ==========================================


# Test 20

def test_repository_atomic_rollback(
    repository,
    repository_data,
    test_session_factory
):

    citizen_id = repository_data["citizen_one"].id

    original_count = repository.count(

        ComplaintFilter()
    )

    # Create a complaint without committing.

    complaint = repository.create(

        new_complaint(repository_data)
    )

    complaint_id = complaint.id

    reference_id = complaint.reference_id

    # Stage a valid initial history event.

    repository.add_history(

        ComplaintStatusHistory(

            complaint_id=complaint_id,

            changed_by_id=citizen_id,

            previous_status=None,

            new_status="pending",

            remarks="Complaint registered."
        )
    )

    # Introduce an invalid status history record.

    invalid_history = ComplaintStatusHistory(

        complaint_id=complaint_id,

        changed_by_id=citizen_id,

        previous_status="pending",

        new_status="invalid-status"
    )

    with pytest.raises(IntegrityError):

        repository.add_history(invalid_history)

    repository.rollback()

    # Verify both complaint and history were rolled back.

    with test_session_factory() as db:

        fresh_repository = ComplaintRepository(db)

        assert fresh_repository.get_by_reference(

            reference_id

        ) is None

        assert fresh_repository.get_history(

            complaint_id

        ) == []

        assert fresh_repository.count(

            ComplaintFilter()

        ) == original_count