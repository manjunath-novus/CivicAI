"""Authenticated chatbot conversation REST APIs."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, status

from ...models import User

from ...schemas.chatbot import (
    ConversationStart,
    ConversationResponse,
    ChatMessageRequest,
    ChatResponse,
    ConversationHistoryResponse
)

from ...services.chatbot_service import ChatbotService

from ..dependencies import (
    require_citizen,
    get_chatbot_service
)


router = APIRouter(
    prefix="/chatbot",
    tags=["Intelligent Grievance Chatbot"]
)


CitizenUser = Annotated[
    User,
    Depends(require_citizen)
]


ChatbotServiceDependency = Annotated[
    ChatbotService,
    Depends(get_chatbot_service)
]


SessionID = Annotated[
    UUID,
    Path(description="Unique conversation session identifier")
]


# ==========================================
# START CONVERSATION
# ==========================================


@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a chatbot conversation"
)
def start_conversation(
    data: ConversationStart,
    current_user: CitizenUser,
    service: ChatbotServiceDependency
):

    """Create a new conversation for the citizen."""

    return service.start_conversation(
        actor=current_user
    )


# ==========================================
# GET CONVERSATION
# ==========================================


@router.get(
    "/conversations/{session_id}",
    response_model=ConversationResponse,
    summary="Retrieve chatbot conversation"
)
def get_conversation(
    session_id: SessionID,
    current_user: CitizenUser,
    service: ChatbotServiceDependency
):

    """Retrieve the citizen's conversation state."""

    return service.get_conversation(
        session_id=str(session_id),
        actor=current_user
    )


# ==========================================
# SEND MESSAGE
# ==========================================


@router.post(
    "/conversations/{session_id}/messages",
    response_model=ChatResponse,
    summary="Send a message to the chatbot"
)
def send_message(
    session_id: SessionID,
    data: ChatMessageRequest,
    current_user: CitizenUser,
    service: ChatbotServiceDependency
):

    """
    Process a citizen message.

    Supports complaint registration, information
    collection, confirmation, cancellation and
    complaint tracking.
    """

    return service.send_message(
        session_id=str(session_id),
        data=data,
        actor=current_user
    )


# ==========================================
# GET MESSAGE HISTORY
# ==========================================


@router.get(
    "/conversations/{session_id}/messages",
    response_model=ConversationHistoryResponse,
    summary="Retrieve conversation message history"
)
def get_conversation_history(
    session_id: SessionID,
    current_user: CitizenUser,
    service: ChatbotServiceDependency
):

    """Retrieve messages belonging to the citizen."""

    return service.get_history(
        session_id=str(session_id),
        actor=current_user
    )