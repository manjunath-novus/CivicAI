from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
)

from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_current_user
from backend.app.database.session import get_db
from backend.app.models.user import User

from backend.app.repositories.notification_repository import (
    NotificationRepository,
)

from backend.app.schemas.notification import (
    NotificationResponse,
    NotificationListResponse,
    UnreadCountResponse,
    MarkAllReadResponse,
)


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


def require_notification_user(
    user: Annotated[User, Depends(get_current_user)],
) -> User:

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Inactive account.",
        )

    return user


CurrentUser = Annotated[
    User,
    Depends(require_notification_user),
]

Database = Annotated[Session, Depends(get_db)]


@router.get(
    "",
    response_model=NotificationListResponse,
)
def list_notifications(
    user: CurrentUser,
    db: Database,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    unread_only: bool = False,
):

    items, total = NotificationRepository(db).list_for_user(
        user_id=user.id,
        skip=skip,
        limit=limit,
        unread_only=unread_only,
    )

    return NotificationListResponse(
        items=[
            NotificationResponse.model_validate(item)
            for item in items
        ],
        total=total,
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
)
def get_unread_count(
    user: CurrentUser,
    db: Database,
):

    return UnreadCountResponse(
        unread_count=NotificationRepository(db)
        .unread_count(user.id)
    )


@router.patch(
    "/read-all",
    response_model=MarkAllReadResponse,
)
def mark_all_notifications_read(
    user: CurrentUser,
    db: Database,
):

    try:
        count = NotificationRepository(db).mark_all_read(
            user.id
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return MarkAllReadResponse(
        updated_count=count
    )


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
)
def mark_notification_read(
    notification_id: Annotated[int, Path(gt=0)],
    user: CurrentUser,
    db: Database,
):

    try:
        notification = NotificationRepository(db).mark_read(
            user.id,
            notification_id,
        )

        if notification is None:
            raise HTTPException(
                status_code=404,
                detail="Notification not found.",
            )

        response = NotificationResponse.model_validate(
            notification
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise