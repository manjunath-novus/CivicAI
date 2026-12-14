"""Tests for chatbot database models and schemas."""

import pytest

from pydantic import ValidationError

from sqlalchemy.exc import IntegrityError

from backend.app.models import (
    Conversation,
    ConversationMessage,
    ConversationIntent,
    ConversationState,
    MessageRole,
    User
)

from backend.app.core.security import hash_password

from backend.app.schemas.chatbot import (
    ConversationStart,
    ChatMessageRequest,
    CollectedComplaintData,
    ConversationResponse,
    ConversationMessageResponse
)


@pytest.fixture
def citizen_id(test_session_factory):

    with test_session_factory() as db:

        citizen = User(
            name="Chatbot Test Citizen",
            email="chatbot_test@example.com",
            phone="9876544001",
            password_hash=hash_password(
                "ChatbotTest#2026"
            ),
            role="citizen",
            is_active=True
        )

        db.add(citizen)
        db.commit()

        return citizen.id


# Test 1

def test_conversation_defaults(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        assert conversation.id is not None

        assert len(conversation.session_id) == 36

        assert conversation.intent == "unknown"

        assert conversation.state == "active"

        assert conversation.collected_data == {}

        assert conversation.complaint_id is None


# Test 2

def test_unique_session_identifiers(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        first = Conversation(
            citizen_id=citizen_id
        )

        second = Conversation(
            citizen_id=citizen_id
        )

        db.add_all([first, second])
        db.commit()

        assert first.session_id != second.session_id


# Test 3

def test_conversation_data_persistence(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id,
            collected_data={
                "category": "pothole",
                "address": "Fictional Main Road"
            }
        )

        db.add(conversation)
        db.commit()

        conversation_id = conversation.id

    with test_session_factory() as db:

        saved = db.get(
            Conversation,
            conversation_id
        )

        assert saved.collected_data["category"] == (
            "pothole"
        )

        assert saved.collected_data["address"] == (
            "Fictional Main Road"
        )


# Test 4

def test_conversation_state_update(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.commit()

        conversation.intent = (
            ConversationIntent.REGISTER_COMPLAINT.value
        )

        conversation.state = (
            ConversationState.COLLECTING.value
        )

        db.commit()
        db.refresh(conversation)

        assert conversation.intent == (
            "register_complaint"
        )

        assert conversation.state == "collecting"


# Test 5

def test_conversation_message_persistence(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.flush()

        message = ConversationMessage(
            conversation_id=conversation.id,
            role=MessageRole.USER.value,
            content="There is a pothole near my house."
        )

        db.add(message)
        db.commit()
        db.refresh(message)

        assert message.id is not None

        assert message.role == "user"

        assert message.conversation_id == (
            conversation.id
        )


# Tests 6-7

@pytest.mark.parametrize(
    "field,value",
    [
        ("state", "invalid"),
        ("intent", "invalid")
    ]
)
def test_invalid_conversation_enum_rejected(
    test_session_factory,
    citizen_id,
    field,
    value
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id,
            **{field: value}
        )

        db.add(conversation)

        with pytest.raises(IntegrityError):
            db.commit()

        db.rollback()


# Test 8

def test_invalid_message_role_rejected(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.flush()

        message = ConversationMessage(
            conversation_id=conversation.id,
            role="invalid",
            content="Test message"
        )

        db.add(message)

        with pytest.raises(IntegrityError):
            db.commit()

        db.rollback()


# Test 9

def test_valid_chat_message():

    request = ChatMessageRequest(
        message="There is garbage on the road."
    )

    assert request.message == (
        "There is garbage on the road."
    )


# Test 10

def test_chat_message_whitespace_normalized():

    request = ChatMessageRequest(
        message="   Report a pothole   "
    )

    assert request.message == "Report a pothole"


# Tests 11-13

@pytest.mark.parametrize(
    "message",
    [
        "",
        "     ",
        "x" * 2001
    ]
)
def test_invalid_chat_message_rejected(message):

    with pytest.raises(ValidationError):

        ChatMessageRequest(message=message)


# Test 14

def test_chat_request_protected_fields():

    with pytest.raises(ValidationError):

        ChatMessageRequest(
            message="Report pothole",
            citizen_id=999999
        )


# Test 15

def test_conversation_start_protected_fields():

    with pytest.raises(ValidationError):

        ConversationStart(
            citizen_id=999999
        )


# Test 16

def test_missing_complaint_fields():

    data = CollectedComplaintData(
        category="pothole"
    )

    assert data.missing_fields() == [
        "title",
        "description",
        "address"
    ]

    assert data.is_complete() is False


# Test 17

def test_complete_complaint_data():

    data = CollectedComplaintData(
        category="pothole",
        title="Large pothole",
        description=(
            "A large pothole is blocking "
            "vehicles on the main road."
        ),
        address="Fictional Main Road, Bengaluru"
    )

    assert data.is_complete() is True

    assert data.missing_fields() == []


# Test 18

def test_invalid_complaint_category():

    with pytest.raises(ValidationError):

        CollectedComplaintData(
            category="invalid_category"
        )


# Test 19

def test_conversation_response_serialization(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        response = ConversationResponse.model_validate(
            conversation
        )

        assert response.session_id == (
            conversation.session_id
        )

        assert response.state == "active"

        assert response.created_at.tzinfo is not None


# Test 20

def test_message_response_serialization(
    test_session_factory,
    citizen_id
):

    with test_session_factory() as db:

        conversation = Conversation(
            citizen_id=citizen_id
        )

        db.add(conversation)
        db.flush()

        message = ConversationMessage(
            conversation_id=conversation.id,
            role="assistant",
            content="How can I help you?"
        )

        db.add(message)
        db.commit()
        db.refresh(message)

        response = (
            ConversationMessageResponse.model_validate(
                message
            )
        )

        assert response.role == "assistant"

        assert response.content == (
            "How can I help you?"
        )

        assert response.created_at.tzinfo is not None