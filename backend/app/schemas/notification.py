from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    complaint_id: int | None
    event_type: str
    title: str
    message: str
    created_at: datetime
    read_at: datetime | None


class NotificationListResponse(BaseModel):

    items: list[NotificationResponse]
    total: int


class UnreadCountResponse(BaseModel):

    unread_count: int


class MarkAllReadResponse(BaseModel):

    updated_count: int