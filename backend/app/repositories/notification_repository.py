from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from backend.app.models.notification import Notification


class NotificationRepository:

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        complaint_id: int | None,
        event_type: str,
        title: str,
        message: str,
    ) -> Notification:

        notification = Notification(
            user_id=user_id,
            complaint_id=complaint_id,
            event_type=event_type,
            title=title,
            message=message,
        )

        self.db.add(notification)

        # The caller owns the transaction.
        return notification

    def list_for_user(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
        unread_only: bool = False,
    ) -> tuple[list[Notification], int]:

        conditions = [
            Notification.user_id == user_id,
        ]

        if unread_only:
            conditions.append(
                Notification.read_at.is_(None)
            )

        total = self.db.scalar(
            select(func.count(Notification.id))
            .where(*conditions)
        )

        items = self.db.scalars(
            select(Notification)
            .where(*conditions)
            .order_by(
                Notification.created_at.desc(),
                Notification.id.desc(),
            )
            .offset(skip)
            .limit(limit)
        ).all()

        return list(items), int(total or 0)

    def unread_count(self, user_id: int) -> int:

        return int(
            self.db.scalar(
                select(func.count(Notification.id))
                .where(
                    Notification.user_id == user_id,
                    Notification.read_at.is_(None),
                )
            ) or 0
        )

    def mark_read(
        self,
        user_id: int,
        notification_id: int,
    ) -> Notification | None:

        self.db.execute(
            update(Notification)
            .where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
                Notification.read_at.is_(None),
            )
            .values(
                read_at=datetime.now(timezone.utc)
            )
        )

        return self.db.scalar(
            select(Notification)
            .where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
            .execution_options(populate_existing=True)
        )

    def mark_all_read(self, user_id: int) -> int:

        result = self.db.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.read_at.is_(None),
            )
            .values(
                read_at=datetime.now(timezone.utc)
            )
        )

        return int(result.rowcount)