import logging

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Path,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.api.dependencies import (
    get_current_user,
)

from backend.app.models.user import User
from backend.app.models.complaint import Complaint
from backend.app.models.attachment import (
    ComplaintAttachment,
)

from backend.app.schemas.attachment import (
    AttachmentKind,
    AttachmentResponse,
)

from backend.app.services.attachment_permissions import (
    ensure_attachment_access,
    ensure_attachment_upload_allowed,
)

from backend.app.services.image_storage import (
    attachment_path,
    remove_image,
    save_image,
    validate_image,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/complaints",
    tags=["Attachments"],
)

Database = Annotated[
    Session,
    Depends(get_db),
]

CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

ComplaintId = Annotated[
    int,
    Path(gt=0),
]


EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


@router.post(
    "/{complaint_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_attachment(
    complaint_id: ComplaintId,
    db: Database,
    actor: CurrentUser,
    kind: Annotated[
        AttachmentKind,
        Form(),
    ],
    file: Annotated[
        UploadFile,
        File(),
    ],
) -> AttachmentResponse:

    try:
        complaint = db.get(
            Complaint,
            complaint_id,
            with_for_update=True,
        )

        ensure_attachment_upload_allowed(
            actor,
            complaint,
            kind,
        )

        validated = validate_image(
            file.file
        )

        attachment_id = str(uuid4())

        attachment = ComplaintAttachment(
            id=attachment_id,
            complaint_id=complaint_id,
            uploaded_by=actor.id,
            kind=kind.value,
            content_type=validated.content_type,
            size_bytes=validated.size_bytes,
            width=validated.width,
            height=validated.height,
            created_at=datetime.now(
                timezone.utc
            ),
        )

        try:
            save_image(
                attachment_id,
                validated,
            )

        except OSError as exc:
            logger.exception(
                "Attachment storage failed."
            )

            raise HTTPException(
                status_code=503,
                detail=(
                    "Attachment storage is "
                    "temporarily unavailable."
                ),
            ) from exc

        try:
            db.add(attachment)
            db.flush()

        except SQLAlchemyError as exc:
            db.rollback()

            try:
                remove_image(
                    attachment_id
                )

            except OSError:
                logger.exception(
                    "Attachment cleanup failed: %s",
                    attachment_id,
                )

            logger.exception(
                "Attachment database insert failed."
            )

            raise HTTPException(
                status_code=503,
                detail="Unable to save attachment.",
            ) from exc

        response = AttachmentResponse.model_validate(
            attachment
        )

        try:
            db.commit()

        except SQLAlchemyError as exc:
            db.rollback()

            # Commit outcome can be uncertain during
            # connection failures. Preserve the file
            # for later reconciliation.
            logger.exception(
                "Attachment commit failed: %s",
                attachment_id,
            )

            raise HTTPException(
                status_code=503,
                detail=(
                    "Unable to confirm attachment "
                    "persistence."
                ),
            ) from exc

        return response

    finally:
        file.file.close()


@router.get(
    "/{complaint_id}/attachments",
    response_model=list[AttachmentResponse],
)
def list_attachments(
    complaint_id: ComplaintId,
    db: Database,
    actor: CurrentUser,
    skip: Annotated[
        int,
        Query(ge=0),
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
):

    complaint = db.get(
        Complaint,
        complaint_id,
    )

    ensure_attachment_access(
        actor,
        complaint,
    )

    statement = (
        select(ComplaintAttachment)
        .where(
            ComplaintAttachment.complaint_id
            == complaint_id
        )
        .order_by(
            ComplaintAttachment.created_at.asc(),
            ComplaintAttachment.id.asc(),
        )
        .offset(skip)
        .limit(limit)
    )

    return list(
        db.scalars(statement).all()
    )


@router.get(
    "/{complaint_id}/attachments/{attachment_id}",
    response_class=FileResponse,
)
def download_attachment(
    complaint_id: ComplaintId,
    attachment_id: UUID,
    db: Database,
    actor: CurrentUser,
):

    complaint = db.get(
        Complaint,
        complaint_id,
    )

    ensure_attachment_access(
        actor,
        complaint,
    )

    attachment = db.get(
        ComplaintAttachment,
        str(attachment_id),
    )

    if (
        attachment is None
        or attachment.complaint_id
        != complaint_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Attachment not found.",
        )

    path = attachment_path(
        attachment.id
    )

    if not path.is_file():
        logger.error(
            "Attachment file missing: %s",
            attachment.id,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Attachment file is "
                "temporarily unavailable."
            ),
        )

    extension = EXTENSIONS.get(
        attachment.content_type
    )

    if extension is None:
        raise HTTPException(
            status_code=503,
            detail="Attachment format unavailable.",
        )

    return FileResponse(
        path=path,
        media_type=attachment.content_type,
        filename=(
            f"{attachment.id}.{extension}"
        ),
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )