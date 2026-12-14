"""Database models for chatbot conversations."""

from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import (
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
    JSON
)

from sqlalchemy.orm import Mapped, mapped_column

from ..database.base import Base


class ConversationIntent(StrEnum):

    UNKNOWN = "unknown"
    REGISTER_COMPLAINT = "register_complaint"
    TRACK_COMPLAINT = "track_complaint"
    HELP = "help"


class ConversationState(StrEnum):

    ACTIVE = "active"
    COLLECTING = "collecting"
    CONFIRMING = "confirming"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class MessageRole(StrEnum):

    USER = "user"
    ASSISTANT = "assistant"


def utc_now():

    return datetime.now(timezone.utc)


class Conversation(Base):

    __tablename__ = "conversations"

    __table_args__ = (
        CheckConstraint(
            "intent IN ('unknown', 'register_complaint', "
            "'track_complaint', 'help')",
            name="ck_conversations_valid_intent"
        ),

        CheckConstraint(
            "state IN ('active', 'collecting', "
            "'confirming', 'completed', 'cancelled')",
            name="ck_conversations_valid_state"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    session_id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        index=True,
        nullable=False,
        default=lambda: str(uuid4())
    )

    citizen_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    complaint_id: Mapped[int | None] = mapped_column(
        ForeignKey("complaints.id"),
        nullable=True
    )

    intent: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default=ConversationIntent.UNKNOWN.value
    )

    state: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ConversationState.ACTIVE.value
    )

    collected_data: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )


class ConversationMessage(Base):

    __tablename__ = "conversation_messages"

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant')",
            name="ck_conversation_messages_valid_role"
        ),

        CheckConstraint(
            "length(content) > 0",
            name="ck_conversation_messages_content"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now
    )