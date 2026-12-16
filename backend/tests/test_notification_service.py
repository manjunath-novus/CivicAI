from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.app.services.notification_service import (
    NotificationService,
)


@pytest.fixture
def service():

    service = NotificationService(MagicMock())
    service.repository = MagicMock()

    return service


@pytest.fixture
def complaint():

    return SimpleNamespace(
        id=10,
        reference_id="CIV-2026-TEST",
        citizen_id=1,
        officer_id=2,
        status="pending",
    )


def recipients(service):

    return [
        call.kwargs["user_id"]
        for call in service.repository.create.call_args_list
    ]


def test_registration_notifies_citizen(service, complaint):

    service.complaint_registered(complaint)

    assert recipients(service) == [1]


def test_assignment_notifies_citizen_and_officer(
    service, complaint,
):

    service.officer_assigned(complaint)

    assert recipients(service) == [1, 2]


def test_reassignment_notifies_previous_officer(
    service, complaint,
):

    service.officer_assigned(
        complaint, previous_officer_id=3,
    )

    assert recipients(service) == [1, 2, 3]


def test_same_officer_does_not_duplicate_notification(
    service, complaint,
):

    service.officer_assigned(
        complaint, previous_officer_id=2,
    )

    service.repository.create.assert_not_called()


@pytest.mark.parametrize(
    "status",
    ["in_progress", "resolved", "closed", "rejected"],
)
def test_status_change_notifies_citizen(
    service, complaint, status,
):

    complaint.status = status

    service.status_changed(
        complaint, previous_status="assigned",
    )

    assert recipients(service) == [1]


def test_reopened_complaint_notifies_officer(
    service, complaint,
):

    complaint.status = "in_progress"

    service.status_changed(
        complaint, previous_status="resolved",
    )

    assert recipients(service) == [1, 2]


def test_unchanged_status_does_not_notify(
    service, complaint,
):

    service.status_changed(
        complaint, previous_status="pending",
    )

    service.repository.create.assert_not_called()


def test_unflushed_complaint_is_rejected(
    service, complaint,
):

    complaint.id = None

    with pytest.raises(ValueError):
        service.complaint_registered(complaint)