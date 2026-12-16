import pytest

from sqlalchemy import event, func, select

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    Notification,
)

from .conftest import API


def database_snapshot(
    session_factory,
    complaint_id=None,
):

    with session_factory() as db:

        snapshot = {
            "complaints": db.scalar(
                select(func.count(Complaint.id))
            ),

            "history": db.scalar(
                select(
                    func.count(
                        ComplaintStatusHistory.id
                    )
                )
            ),

            "notifications": db.scalar(
                select(func.count(Notification.id))
            ),
        }

        if complaint_id is not None:

            complaint = db.get(
                Complaint,
                complaint_id,
            )

            assert complaint is not None

            snapshot.update({
                "status": complaint.status,
                "officer_id": complaint.officer_id,
                "resolved_at": complaint.resolved_at,
            })

        return snapshot


@pytest.fixture
def fail_notification_insert():

    def reject_insert(
        mapper,
        connection,
        target,
    ):

        raise RuntimeError(
            "Simulated notification insertion failure."
        )

    event.listen(
        Notification,
        "before_insert",
        reject_insert,
    )

    try:
        yield

    finally:
        event.remove(
            Notification,
            "before_insert",
            reject_insert,
        )


def test_registration_rolls_back_when_notification_fails(
    client,
    actors,
    session_factory,
    complaint_payload,
    fail_notification_insert,
):

    before = database_snapshot(
        session_factory
    )

    response = client.post(
        f"{API}/complaints",
        headers=actors["citizen"].headers,
        json=complaint_payload,
    )

    assert response.status_code == 500

    after = database_snapshot(
        session_factory
    )

    assert after == before


def test_assignment_rolls_back_when_notification_fails(
    client,
    actors,
    session_factory,
    registered_complaint,
    request,
):

    complaint_id = registered_complaint["id"]

    before = database_snapshot(
        session_factory,
        complaint_id,
    )

    # Activate the failure only after the initial
    # complaint registration has succeeded.
    request.getfixturevalue(
        "fail_notification_insert"
    )

    response = client.patch(
        f"{API}/admin/complaints/{complaint_id}/assign",

        headers=actors["admin"].headers,

        json={
            "officer_id": actors["officer"].id,
            "remarks": "Assignment must roll back.",
        },
    )

    assert response.status_code == 500

    after = database_snapshot(
        session_factory,
        complaint_id,
    )

    assert after == before

    assert after["status"] == "pending"

    assert after["officer_id"] is None


def test_status_update_rolls_back_when_notification_fails(
    client,
    actors,
    session_factory,
    assigned_complaint,
    request,
):

    complaint_id = assigned_complaint["id"]

    before = database_snapshot(
        session_factory,
        complaint_id,
    )

    request.getfixturevalue(
        "fail_notification_insert"
    )

    response = client.patch(
        f"{API}/officers/complaints/"
        f"{complaint_id}/status",

        headers=actors["officer"].headers,

        json={
            "status": "in_progress",
            "remarks": "Status update must roll back.",
        },
    )

    assert response.status_code == 500

    after = database_snapshot(
        session_factory,
        complaint_id,
    )

    assert after == before

    assert after["status"] == "assigned"


def test_notification_ownership_is_enforced(
    client,
    actors,
    registered_complaint,
):

    owner = actors["citizen"]

    other = actors["other_citizen"]

    response = client.get(
        f"{API}/notifications",
        headers=owner.headers,
    )

    assert response.status_code == 200

    notifications = response.json()["items"]

    assert len(notifications) == 1

    notification_id = notifications[0]["id"]

    unauthorized = client.patch(
        f"{API}/notifications/"
        f"{notification_id}/read",

        headers=other.headers,
    )

    assert unauthorized.status_code == 404

    other_list = client.get(
        f"{API}/notifications",
        headers=other.headers,
    )

    assert other_list.status_code == 200

    assert other_list.json()["total"] == 0

    owner_count = client.get(
        f"{API}/notifications/unread-count",
        headers=owner.headers,
    )

    assert owner_count.json()["unread_count"] == 1


def test_mark_read_persists_and_preserves_timestamp(
    client,
    actors,
    session_factory,
    registered_complaint,
):

    headers = actors["citizen"].headers

    response = client.get(
        f"{API}/notifications",
        headers=headers,
    )

    notification_id = (
        response.json()["items"][0]["id"]
    )

    path = (
        f"{API}/notifications/"
        f"{notification_id}/read"
    )

    first = client.patch(
        path,
        headers=headers,
    )

    assert first.status_code == 200

    timestamp = first.json()["read_at"]

    assert timestamp is not None

    second = client.patch(
        path,
        headers=headers,
    )

    assert second.status_code == 200

    assert second.json()["read_at"] == timestamp

    count = client.get(
        f"{API}/notifications/unread-count",
        headers=headers,
    )

    assert count.json()["unread_count"] == 0

    with session_factory() as db:

        stored = db.get(
            Notification,
            notification_id,
        )

        assert stored.read_at is not None


def test_mark_all_read_does_not_affect_other_users(
    client,
    actors,
    assigned_complaint,
):

    citizen_headers = (
        actors["citizen"].headers
    )

    officer_headers = (
        actors["officer"].headers
    )

    first = client.patch(
        f"{API}/notifications/read-all",
        headers=citizen_headers,
    )

    assert first.status_code == 200

    assert first.json()["updated_count"] == 2

    second = client.patch(
        f"{API}/notifications/read-all",
        headers=citizen_headers,
    )

    assert second.status_code == 200

    assert second.json()["updated_count"] == 0

    citizen_count = client.get(
        f"{API}/notifications/unread-count",
        headers=citizen_headers,
    )

    officer_count = client.get(
        f"{API}/notifications/unread-count",
        headers=officer_headers,
    )

    assert citizen_count.json()["unread_count"] == 0

    assert officer_count.json()["unread_count"] == 1