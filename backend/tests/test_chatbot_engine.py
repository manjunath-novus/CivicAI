"""Tests for intent recognition and chatbot conversations."""

import pytest

from sqlalchemy import select, func

from backend.app.core.security import hash_password

from backend.app.core.exceptions import (
    ForbiddenException,
    ConflictException,
    ResourceNotFoundException
)

from backend.app.models import (
    User,
    Complaint,
    ComplaintStatusHistory,
    Conversation,
    ConversationMessage
)

from backend.app.schemas.chatbot import (
    ChatMessageRequest
)

from backend.app.services.intent_service import (
    IntentService
)

from backend.app.services.chatbot_service import (
    ChatbotService
)


@pytest.fixture
def intent_service():

    return IntentService()


@pytest.fixture
def chatbot_context(test_session_factory):

    with test_session_factory() as db:

        password_hash = hash_password(
            "ChatbotEngine#2026"
        )

        citizen = User(
            name="Chatbot Engine Citizen",
            email="chat_engine@example.com",
            phone="9876545001",
            password_hash=password_hash,
            role="citizen",
            is_active=True
        )

        other_citizen = User(
            name="Other Chatbot Citizen",
            email="chat_other@example.com",
            phone="9876545002",
            password_hash=password_hash,
            role="citizen",
            is_active=True
        )

        db.add_all([
            citizen,
            other_citizen
        ])

        db.commit()

        yield {
            "db": db,
            "service": ChatbotService(db),
            "citizen": citizen,
            "other_citizen": other_citizen,
            "session_factory": test_session_factory
        }


def send(context, session_id, message, actor=None):

    return context["service"].send_message(

        session_id=session_id,

        data=ChatMessageRequest(
            message=message
        ),

        actor=(
            actor
            if actor is not None
            else context["citizen"]
        )
    )


def start(context):

    response = (
        context["service"].start_conversation(
            context["citizen"]
        )
    )

    return response.session_id


def prepare_confirmation(context):

    session_id = start(context)

    send(
        context,
        session_id,
        "Report a pothole"
    )

    send(
        context,
        session_id,
        "Large pothole on main road"
    )

    send(
        context,
        session_id,
        "A large pothole is blocking "
        "vehicles on the main road."
    )

    response = send(
        context,
        session_id,
        "Fictional Main Road, Bengaluru"
    )

    assert response.state == "confirming"

    return session_id


def count_records(db, model):

    return db.scalar(
        select(func.count()).select_from(model)
    )


# Tests 1-8: Category recognition.


@pytest.mark.parametrize(
    "message,expected",
    [
        ("There is a pothole", "pothole"),
        ("Garbage on the road", "garbage"),
        ("Street light is broken", "streetlight"),
        ("There is no water", "water_supply"),
        ("Blocked drain", "drainage"),
        ("Public toilet is dirty", "sanitation"),
        ("Broken bench in a park", "public_property"),
        ("other", "other")
    ]
)
def test_category_detection(
    intent_service,
    message,
    expected
):

    assert intent_service.detect_category(
        message
    ) == expected


# Tests 9-13: Intent recognition.


@pytest.mark.parametrize(
    "message,expected",
    [
        ("Report a pothole", "register_complaint"),
        ("Track my complaint", "track_complaint"),
        ("CIV-2026-A1B2C3D4E5F6", "track_complaint"),
        ("Hello", "help"),
        ("Random sentence", "unknown")
    ]
)
def test_intent_detection(
    intent_service,
    message,
    expected
):

    assert intent_service.detect_intent(
        message
    ) == expected


# Test 14.


def test_extract_reference(intent_service):

    reference = intent_service.extract_reference(
        "Track civ-2026-a1b2c3d4e5f6 please"
    )

    assert reference == (
        "CIV-2026-A1B2C3D4E5F6"
    )


# Test 15.


def test_ambiguous_category_detection(
    intent_service
):

    assert intent_service.detect_category(
        "Pothole and garbage"
    ) is None


# Test 16.


def test_start_conversation(chatbot_context):

    context = chatbot_context

    session_id = start(context)

    response = (
        context["service"].get_conversation(
            session_id,
            context["citizen"]
        )
    )

    assert response.state == "active"

    assert response.intent == "unknown"

    assert response.citizen_id == (
        context["citizen"].id
    )

    history = context["service"].get_history(
        session_id,
        context["citizen"]
    )

    assert len(history.messages) == 1

    assert history.messages[0].role == "assistant"


# Test 17.


def test_conversation_ownership(chatbot_context):

    context = chatbot_context

    session_id = start(context)

    with pytest.raises(ResourceNotFoundException):

        context["service"].get_conversation(
            session_id,
            context["other_citizen"]
        )

    with pytest.raises(ResourceNotFoundException):

        context["service"].get_history(
            session_id,
            context["other_citizen"]
        )

    with pytest.raises(ResourceNotFoundException):

        send(
            context,
            session_id,
            "Report pothole",
            context["other_citizen"]
        )


# Test 18.


def test_admin_cannot_start_chatbot(
    chatbot_context
):

    context = chatbot_context

    admin = context["db"].scalar(
        select(User).where(
            User.role == "admin"
        )
    )

    assert admin is not None

    with pytest.raises(ForbiddenException):

        context["service"].start_conversation(admin)


# Test 19.


def test_registration_collects_missing_fields(
    chatbot_context
):

    context = chatbot_context

    session_id = start(context)

    response = send(
        context,
        session_id,
        "Report a pothole"
    )

    assert response.intent == "register_complaint"

    assert response.state == "collecting"

    assert response.collected_data.category == (
        "pothole"
    )

    assert response.missing_fields == [
        "title",
        "description",
        "address"
    ]


# Test 20.


def test_unknown_category_requires_clarification(
    chatbot_context
):

    context = chatbot_context

    session_id = start(context)

    response = send(
        context,
        session_id,
        "Register a complaint"
    )

    assert response.state == "collecting"

    assert "category" in response.missing_fields

    response = send(
        context,
        session_id,
        "garbage"
    )

    assert response.collected_data.category == (
        "garbage"
    )

    assert "category" not in response.missing_fields


# Test 21.


def test_invalid_title_is_rejected(
    chatbot_context
):

    context = chatbot_context

    session_id = start(context)

    send(
        context,
        session_id,
        "Report a pothole"
    )

    response = send(
        context,
        session_id,
        "abc"
    )

    assert response.state == "collecting"

    assert response.collected_data.title is None

    assert "title" in response.missing_fields


# Test 22.


def test_complete_data_requires_confirmation(
    chatbot_context
):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    conversation = (
        context["service"].get_conversation(
            session_id,
            context["citizen"]
        )
    )

    assert conversation.state == "confirming"

    assert conversation.collected_data.is_complete()

    assert count_records(
        context["db"],
        Complaint
    ) == 0


# Test 23.


def test_confirmed_complaint_is_persisted(
    chatbot_context
):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    response = send(
        context,
        session_id,
        "yes"
    )

    assert response.state == "completed"

    assert response.complaint_id is not None

    assert response.reference_id.startswith("CIV-")

    assert response.requires_confirmation is False

    with context["session_factory"]() as db:

        complaint = db.get(
            Complaint,
            response.complaint_id
        )

        assert complaint is not None

        assert complaint.status == "pending"

        assert complaint.category == "pothole"

        assert complaint.citizen_id == (
            context["citizen"].id
        )

        assert count_records(
            db,
            ComplaintStatusHistory
        ) == 1

        conversation = db.scalar(
            select(Conversation).where(
                Conversation.session_id == session_id
            )
        )

        assert conversation.complaint_id == complaint.id

        assert conversation.state == "completed"


# Test 24.


def test_duplicate_confirmation_is_rejected(
    chatbot_context
):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    send(context, session_id, "yes")

    with pytest.raises(ConflictException):

        send(context, session_id, "yes")

    assert count_records(
        context["db"],
        Complaint
    ) == 1


# Test 25.


def test_cancel_registration(chatbot_context):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    response = send(
        context,
        session_id,
        "no"
    )

    assert response.state == "cancelled"

    assert response.complaint_id is None

    assert count_records(
        context["db"],
        Complaint
    ) == 0


# Test 26.


def test_global_cancel_command(chatbot_context):

    context = chatbot_context

    session_id = start(context)

    send(
        context,
        session_id,
        "Report pothole"
    )

    response = send(
        context,
        session_id,
        "cancel"
    )

    assert response.state == "cancelled"

    with pytest.raises(ConflictException):

        send(
            context,
            session_id,
            "continue"
        )


# Test 27.


def test_tracking_existing_complaint(
    chatbot_context
):

    context = chatbot_context

    registration_session = (
        prepare_confirmation(context)
    )

    created = send(
        context,
        registration_session,
        "yes"
    )

    tracking_session = start(context)

    response = send(
        context,
        tracking_session,
        "Track my complaint"
    )

    assert response.intent == "track_complaint"

    assert response.state == "collecting"

    response = send(
        context,
        tracking_session,
        created.reference_id
    )

    assert response.state == "completed"

    assert response.complaint_id == (
        created.complaint_id
    )

    assert "pending" in response.reply


# Test 28.


def test_tracking_another_citizen_is_denied(
    chatbot_context
):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    created = send(
        context,
        session_id,
        "yes"
    )

    other_session = (
        context["service"].start_conversation(
            context["other_citizen"]
        )
    )

    response = send(

        context,

        other_session.session_id,

        created.reference_id,

        actor=context["other_citizen"]
    )

    assert response.complaint_id is None

    assert "not found" in response.reply.lower()


# Test 29.


def test_conversation_history_order(
    chatbot_context
):

    context = chatbot_context

    session_id = start(context)

    send(
        context,
        session_id,
        "Hello"
    )

    history = context["service"].get_history(
        session_id,
        context["citizen"]
    )

    assert [
        message.role
        for message in history.messages
    ] == [
        "assistant",
        "user",
        "assistant"
    ]


# Test 30.


def test_submission_rolls_back_when_message_fails(
    chatbot_context,
    monkeypatch
):

    context = chatbot_context

    session_id = prepare_confirmation(context)

    repository = context["service"].conversations

    original_add_message = repository.add_message

    def failing_add_message(
        conversation_id,
        role,
        content
    ):

        message = original_add_message(
            conversation_id,
            role,
            content
        )

        if role == "assistant":

            raise RuntimeError(
                "Simulated chatbot message failure"
            )

        return message

    with context["session_factory"]() as db:

        original_count = count_records(
            db,
            ConversationMessage
        )

    with monkeypatch.context() as patch:

        patch.setattr(
            repository,
            "add_message",
            failing_add_message
        )

        with pytest.raises(
            RuntimeError,
            match="Simulated chatbot message failure"
        ):

            send(
                context,
                session_id,
                "yes"
            )

    with context["session_factory"]() as db:

        assert count_records(
            db,
            Complaint
        ) == 0

        assert count_records(
            db,
            ComplaintStatusHistory
        ) == 0

        assert count_records(
            db,
            ConversationMessage
        ) == original_count

        conversation = db.scalar(
            select(Conversation).where(
                Conversation.session_id == session_id
            )
        )

        assert conversation.state == "confirming"

        assert conversation.complaint_id is None

    # Verify successful retry after rollback.

    response = send(
        context,
        session_id,
        "yes"
    )

    assert response.state == "completed"

    assert response.complaint_id is not None