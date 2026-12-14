"""Pydantic schemas for chatbot requests and responses."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator
)

from ..models import (
    ConversationIntent,
    ConversationState,
    MessageRole,
    ComplaintCategory
)


class ConversationStart(BaseModel):

    model_config = ConfigDict(extra="forbid")


class ChatMessageRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    message: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=2000
        )
    ]


class CollectedComplaintData(BaseModel):

    model_config = ConfigDict(extra="forbid")

    category: ComplaintCategory | None = None

    title: str | None = Field(
        default=None,
        min_length=5,
        max_length=200
    )

    description: str | None = Field(
        default=None,
        min_length=20,
        max_length=5000
    )

    address: str | None = Field(
        default=None,
        min_length=5,
        max_length=500
    )

    @field_validator(
        "title",
        "description",
        "address",
        mode="before"
    )
    @classmethod
    def normalize_text(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    def missing_fields(self) -> list[str]:

        return [
            name
            for name in (
                "category",
                "title",
                "description",
                "address"
            )
            if getattr(self, name) is None
        ]

    def is_complete(self) -> bool:

        return not self.missing_fields()


class ConversationResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    session_id: str

    citizen_id: int

    complaint_id: int | None = None

    intent: ConversationIntent

    state: ConversationState

    collected_data: CollectedComplaintData

    created_at: datetime

    updated_at: datetime

    @field_validator(
        "created_at",
        "updated_at"
    )
    @classmethod
    def normalize_datetime(cls, value):

        if value.tzinfo is None:
            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )


class ConversationMessageResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    role: MessageRole

    content: str

    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def normalize_datetime(cls, value):

        if value.tzinfo is None:
            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(
            timezone.utc
        )


class ChatResponse(BaseModel):

    session_id: str

    reply: str

    intent: ConversationIntent

    state: ConversationState

    collected_data: CollectedComplaintData

    missing_fields: list[str] = Field(
        default_factory=list
    )

    complaint_id: int | None = None

    reference_id: str | None = None

    requires_confirmation: bool = False


class ConversationHistoryResponse(BaseModel):

    session_id: str

    messages: list[ConversationMessageResponse]