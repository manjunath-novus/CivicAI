from types import SimpleNamespace

import pytest

from fastapi import HTTPException

from backend.app.schemas.attachment import (
    AttachmentKind,
)

from backend.app.services.attachment_permissions import (
    ensure_attachment_access,
    ensure_attachment_upload_allowed,
)


def make_actor(
    role,
    actor_id,
    department_id=None,
    is_active=True,
):
    return SimpleNamespace(
        id=actor_id,
        role=role,
        department_id=department_id,
        is_active=is_active,
    )


def make_complaint(
    status="pending",
):
    return SimpleNamespace(
        id=1,
        citizen_id=2,
        officer_id=3,
        department_id=1,
        status=status,
    )


@pytest.mark.parametrize(
    "role,actor_id,department_id,allowed",
    [
        ("citizen", 2, None, True),
        ("citizen", 99, None, False),
        ("officer", 3, 1, True),
        ("officer", 4, 1, False),
        ("officer", 3, 2, False),
        ("admin", 1, None, True),
    ],
)
def test_attachment_access_policy(
    role,
    actor_id,
    department_id,
    allowed,
):
    actor = make_actor(
        role,
        actor_id,
        department_id,
    )

    complaint = make_complaint()

    if allowed:
        ensure_attachment_access(
            actor,
            complaint,
        )

    else:
        with pytest.raises(
            HTTPException
        ) as exc:

            ensure_attachment_access(
                actor,
                complaint,
            )

        assert exc.value.status_code == 404


@pytest.mark.parametrize(
    "role,actor_id,department_id,"
    "complaint_status,kind,expected_status",
    [
        (
            "citizen", 2, None,
            "pending",
            "complaint_evidence",
            None,
        ),
        (
            "citizen", 2, None,
            "assigned",
            "complaint_evidence",
            409,
        ),
        (
            "citizen", 2, None,
            "pending",
            "resolution_evidence",
            403,
        ),
        (
            "officer", 3, 1,
            "in_progress",
            "resolution_evidence",
            None,
        ),
        (
            "officer", 3, 1,
            "assigned",
            "resolution_evidence",
            409,
        ),
        (
            "officer", 3, 1,
            "resolved",
            "resolution_evidence",
            409,
        ),
        (
            "officer", 3, 1,
            "in_progress",
            "complaint_evidence",
            403,
        ),
        (
            "admin", 1, None,
            "pending",
            "complaint_evidence",
            403,
        ),
    ],
)
def test_attachment_upload_policy(
    role,
    actor_id,
    department_id,
    complaint_status,
    kind,
    expected_status,
):
    actor = make_actor(
        role,
        actor_id,
        department_id,
    )

    complaint = make_complaint(
        complaint_status
    )

    attachment_kind = AttachmentKind(
        kind
    )

    if expected_status is None:
        ensure_attachment_upload_allowed(
            actor,
            complaint,
            attachment_kind,
        )

    else:
        with pytest.raises(
            HTTPException
        ) as exc:

            ensure_attachment_upload_allowed(
                actor,
                complaint,
                attachment_kind,
            )

        assert (
            exc.value.status_code
            == expected_status
        )


def test_inactive_actor_is_denied():

    actor = make_actor(
        "citizen",
        2,
        is_active=False,
    )

    with pytest.raises(
        HTTPException
    ) as exc:

        ensure_attachment_access(
            actor,
            make_complaint(),
        )

    assert exc.value.status_code == 403