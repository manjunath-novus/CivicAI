"""Persistence operations for chatbot conversations."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..models import (
    Conversation,
    ConversationMessage,
    ConversationState
)


class ConversationRepository:

    def __init__(self, db: Session):

        self.db = db

    def create(
        self,
        citizen_id: int
    ) -> Conversation:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        self.db.add(conversation)
        self.db.flush()
        self.db.refresh(conversation)

        return conversation

    def get_by_session_id(
        self,
        session_id: str,
        citizen_id: int
    ) -> Conversation | None:

        statement = select(Conversation).where(
            Conversation.session_id == session_id,
            Conversation.citizen_id == citizen_id
        )

        return self.db.scalar(statement)

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str
    ) -> ConversationMessage:

        message = ConversationMessage(
            conversation_id=conversation_id,
            role=role,
            content=content
        )

        self.db.add(message)
        self.db.flush()

        return message

    def get_messages(
        self,
        conversation_id: int
    ) -> list[ConversationMessage]:

        statement = (
            select(ConversationMessage)
            .where(
                ConversationMessage.conversation_id
                == conversation_id
            )
            .order_by(
                ConversationMessage.created_at.asc(),
                ConversationMessage.id.asc()
            )
        )

        return list(
            self.db.scalars(statement).all()
        )

    def claim_confirmation(
        self,
        conversation_id: int
    ) -> bool:

        statement = (
            update(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.state
                == ConversationState.CONFIRMING.value,
                Conversation.complaint_id.is_(None)
            )
            .values(
                state=ConversationState.COMPLETED.value
            )
            .execution_options(
                synchronize_session=False
            )
        )

        result = self.db.execute(statement)

        return result.rowcount == 1

    def commit(self):

        self.db.commit()

    def rollback(self):

        self.db.rollback()