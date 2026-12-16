from sqlalchemy import select

from backend.app.models import (
    Complaint,
    ComplaintStatusHistory,
    Notification,
)

from .conftest import API


def get_notification_events(
    client,
    actor,
    complaint_id,
):

    response = client.get(
        f"{API}/notifications",
        headers=actor.headers,
        params={"limit": 100},
    )

    assert response.status_code == 200, (
        response.text
    )

    return [
        item["event_type"]

        for item in response.json()["items"]

        if item["complaint_id"] == complaint_id
    ]


def update_officer_status(
    client,
    actors,
    complaint_id,
    status,
):

    response = client.patch(
        f"{API}/officers/complaints/"
        f"{complaint_id}/status",

        headers=actors["officer"].headers,

        json={
            "status": status,
            "remarks": f"Integration transition: {status}",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()


def test_complete_complaint_lifecycle(
    client,
    actors,
    session_factory,
    assigned_complaint,
):

    complaint_id = assigned_complaint["id"]

    assert assigned_complaint["status"] == "assigned"

    assert assigned_complaint["officer_id"] == (
        actors["officer"].id
    )

    started = update_officer_status(
        client,
        actors,
        complaint_id,
        "in_progress",
    )

    assert started["status"] == "in_progress"

    resolved = update_officer_status(
        client,
        actors,
        complaint_id,
        "resolved",
    )

    assert resolved["status"] == "resolved"

    assert resolved["resolved_at"] is not None

    response = client.patch(
        f"{API}/complaints/{complaint_id}/status",
        headers=actors["citizen"].headers,
        json={
            "status": "closed",
            "remarks": "Resolution accepted.",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    assert response.json()["status"] == "closed"

    with session_factory() as db:

        complaint = db.get(
            Complaint,
            complaint_id,
        )

        assert complaint.status == "closed"

        assert complaint.resolved_at is not None

        history = db.scalars(
            select(ComplaintStatusHistory)

            .where(
                ComplaintStatusHistory.complaint_id
                == complaint_id
            )

            .order_by(
                ComplaintStatusHistory.id.asc()
            )
        ).all()

        assert [
            entry.new_status
            for entry in history
        ] == [
            "pending",
            "assigned",
            "in_progress",
            "resolved",
            "closed",
        ]

        notifications = db.scalars(
            select(Notification)

            .where(
                Notification.complaint_id
                == complaint_id,

                Notification.user_id
                == actors["citizen"].id,
            )

            .order_by(Notification.id.asc())
        ).all()

        assert [
            item.event_type
            for item in notifications
        ] == [
            "complaint_registered",
            "officer_assigned",
            "complaint_in_progress",
            "complaint_resolved",
            "complaint_closed",
        ]

    officer_events = get_notification_events(
        client,
        actors["officer"],
        complaint_id,
    )

    assert officer_events == [
        "assignment_received",
    ]


def test_registration_persists_initial_notification(
    session_factory,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    assert registered_complaint["status"] == "pending"

    with session_factory() as db:

        notifications = db.scalars(
            select(Notification).where(
                Notification.complaint_id == complaint_id,
                Notification.user_id == actors["citizen"].id,
            )
        ).all()

        assert len(notifications) == 1

        assert notifications[0].event_type == (
            "complaint_registered"
        )

        assert notifications[0].read_at is None


def test_citizen_cannot_read_another_citizens_complaint(
    client,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    response = client.get(
        f"{API}/complaints/{complaint_id}",
        headers=actors["other_citizen"].headers,
    )

    assert response.status_code == 404


def test_citizen_cannot_assign_officer(
    client,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    response = client.patch(
        f"{API}/admin/complaints/{complaint_id}/assign",
        headers=actors["citizen"].headers,
        json={
            "officer_id": actors["officer"].id,
        },
    )

    assert response.status_code == 403


def test_admin_cannot_assign_wrong_department_officer(
    client,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    response = client.patch(
        f"{API}/admin/complaints/{complaint_id}/assign",
        headers=actors["admin"].headers,
        json={
            "officer_id": actors["other_officer"].id,
        },
    )

    assert response.status_code == 409

    detail = client.get(
        f"{API}/complaints/{complaint_id}",
        headers=actors["citizen"].headers,
    )

    assert detail.status_code == 200

    assert detail.json()["status"] == "pending"

    assert detail.json()["officer_id"] is None

    events = get_notification_events(
        client,
        actors["citizen"],
        complaint_id,
    )

    assert events == [
        "complaint_registered",
    ]


def test_unassigned_officer_cannot_modify_complaint(
    client,
    actors,
    assigned_complaint,
):

    complaint_id = assigned_complaint["id"]

    response = client.patch(
        f"{API}/officers/complaints/"
        f"{complaint_id}/status",

        headers=actors["other_officer"].headers,

        json={
    "status": "in_progress",
    "remarks": "Attempted unauthorized status update.",
},
    )

    assert response.status_code == 404


def test_invalid_transition_does_not_create_notification(
    client,
    actors,
    assigned_complaint,
):

    complaint_id = assigned_complaint["id"]

    before = get_notification_events(
        client,
        actors["citizen"],
        complaint_id,
    )

    # Assigned -> Resolved is forbidden.
    # Work must first be marked as in_progress.
    response = client.patch(
        f"{API}/officers/complaints/"
        f"{complaint_id}/status",

        headers=actors["officer"].headers,

        json={
    "status": "resolved",
    "remarks": "Attempted invalid lifecycle transition.",
},
    )

    assert response.status_code == 409

    after = get_notification_events(
        client,
        actors["citizen"],
        complaint_id,
    )

    assert after == before


def test_reopening_clears_resolution_timestamp(
    client,
    actors,
    assigned_complaint,
):

    complaint_id = assigned_complaint["id"]

    update_officer_status(
        client,
        actors,
        complaint_id,
        "in_progress",
    )

    update_officer_status(
        client,
        actors,
        complaint_id,
        "resolved",
    )

    response = client.patch(
        f"{API}/complaints/{complaint_id}/status",
        headers=actors["citizen"].headers,
        json={
            "status": "in_progress",
            "remarks": "The issue has not been fully resolved.",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    assert response.json()["status"] == "in_progress"

    assert response.json()["resolved_at"] is None

    citizen_events = get_notification_events(
        client,
        actors["citizen"],
        complaint_id,
    )

    officer_events = get_notification_events(
        client,
        actors["officer"],
        complaint_id,
    )

    assert "complaint_reopened" in citizen_events

    assert "complaint_reopened" in officer_events