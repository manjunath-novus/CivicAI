"""Tests for complaint repository abstract contracts."""

from abc import ABC
from inspect import isabstract, signature

import pytest

from backend.app.interfaces import (
    IUserRepository,
    IDepartmentRepository,
    IComplaintRepository
)

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory
)

from backend.app.schemas.complaint import ComplaintFilter


# ==========================================
# ABSTRACT CLASS TESTS
# ==========================================


# Test 1

def test_complaint_repository_is_abstract():

    assert isabstract(IComplaintRepository)

    assert issubclass(IComplaintRepository, ABC)


# Test 2

def test_complaint_repository_cannot_be_instantiated():

    with pytest.raises(TypeError):

        IComplaintRepository()


# Test 3

def test_complaint_repository_required_methods():

    expected_methods = {

        "create",

        "get_by_id",

        "get_by_reference",

        "get_all",

        "get_by_citizen",

        "get_by_officer",

        "update",

        "add_history",

        "get_history",

        "count",

        "commit",

        "rollback"
    }

    assert (
        IComplaintRepository.__abstractmethods__
        == expected_methods
    )


# Test 4

def test_incomplete_repository_cannot_be_instantiated():

    class IncompleteRepository(IComplaintRepository):

        def get_by_id(
            self,
            complaint_id: int
        ) -> Complaint | None:

            return None

    with pytest.raises(TypeError):

        IncompleteRepository()


# ==========================================
# METHOD CONTRACT TESTS
# ==========================================


# Test 5

def test_create_complaint_contract():

    method = signature(
        IComplaintRepository.create
    )

    assert list(method.parameters) == [

        "self",

        "complaint"
    ]

    assert (
        method.parameters["complaint"].annotation
        is Complaint
    )

    assert method.return_annotation is Complaint


# Test 6

def test_get_by_reference_contract():

    method = signature(
        IComplaintRepository.get_by_reference
    )

    assert list(method.parameters) == [

        "self",

        "reference_id"
    ]

    assert (
        method.parameters["reference_id"].annotation
        is str
    )

    assert method.return_annotation == (
        Complaint | None
    )


# Test 7

def test_citizen_repository_scope_contract():

    method = signature(
        IComplaintRepository.get_by_citizen
    )

    assert list(method.parameters) == [

        "self",

        "citizen_id",

        "filters"
    ]

    assert (
        method.parameters["citizen_id"].annotation
        is int
    )

    assert (
        method.parameters["filters"].annotation
        is ComplaintFilter
    )

    assert method.return_annotation == list[Complaint]


# Test 8

def test_officer_repository_scope_contract():

    method = signature(
        IComplaintRepository.get_by_officer
    )

    assert list(method.parameters) == [

        "self",

        "officer_id",

        "filters"
    ]

    assert (
        method.parameters["officer_id"].annotation
        is int
    )

    assert (
        method.parameters["filters"].annotation
        is ComplaintFilter
    )

    assert method.return_annotation == list[Complaint]


# Test 9

def test_history_repository_contract():

    add_method = signature(
        IComplaintRepository.add_history
    )

    get_method = signature(
        IComplaintRepository.get_history
    )

    assert (
        add_method.parameters["history"].annotation
        is ComplaintStatusHistory
    )

    assert (
        add_method.return_annotation
        is ComplaintStatusHistory
    )

    assert get_method.return_annotation == (
        list[ComplaintStatusHistory]
    )


# Test 10

def test_count_and_transaction_contracts():

    count_method = signature(
        IComplaintRepository.count
    )

    citizen_parameter = (
        count_method.parameters["citizen_id"]
    )

    officer_parameter = (
        count_method.parameters["officer_id"]
    )

    assert citizen_parameter.default is None

    assert officer_parameter.default is None

    assert citizen_parameter.kind.name == (
        "KEYWORD_ONLY"
    )

    assert officer_parameter.kind.name == (
        "KEYWORD_ONLY"
    )

    assert count_method.return_annotation is int

    assert signature(
        IComplaintRepository.commit
    ).return_annotation is None

    assert signature(
        IComplaintRepository.rollback
    ).return_annotation is None

    # Existing Phase 2 interfaces remain available.

    assert isabstract(IUserRepository)

    assert isabstract(IDepartmentRepository)