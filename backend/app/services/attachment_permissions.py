from fastapi import HTTPException

from backend.app.schemas.attachment import (
    AttachmentKind,
)


def ensure_attachment_access(
    actor,
    complaint,
) -> None:

    if not actor.is_active:
        raise HTTPException(
            status_code=403,
            detail="Inactive account.",
        )

    if complaint is None:
        raise HTTPException(
            status_code=404,
            detail="Complaint not found.",
        )

    if actor.role == "admin":
        return

    if (
        actor.role == "citizen"
        and complaint.citizen_id == actor.id
    ):
        return

    if (
        actor.role == "officer"
        and complaint.officer_id == actor.id
        and actor.department_id is not None
        and complaint.department_id
        == actor.department_id
    ):
        return

    raise HTTPException(
        status_code=404,
        detail="Complaint not found.",
    )


def ensure_attachment_upload_allowed(
    actor,
    complaint,
    kind: AttachmentKind,
) -> None:

    ensure_attachment_access(
        actor,
        complaint,
    )

    if (
        actor.role == "citizen"
        and kind
        == AttachmentKind.COMPLAINT_EVIDENCE
    ):

        if complaint.status != "pending":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Complaint evidence can only be "
                    "uploaded while the complaint "
                    "is pending."
                ),
            )

        return

    if (
        actor.role == "officer"
        and kind
        == AttachmentKind.RESOLUTION_EVIDENCE
    ):

        if complaint.status != "in_progress":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Resolution evidence can only "
                    "be uploaded while the complaint "
                    "is in progress."
                ),
            )

        return

    raise HTTPException(
        status_code=403,
        detail=(
            "You are not permitted to upload "
            "this type of attachment."
        ),
    )