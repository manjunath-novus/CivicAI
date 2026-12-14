"""HTTP integration tests for CivicAI chatbot APIs."""

from uuid import uuid4

import pytest

from sqlalchemy import select, func

from backend.app.core.security import hash_password

from backend.app.models import (
    User,
    Complaint,
    Conversation,
    ConversationMessage,
    ComplaintStatusHistory
)


BASE_URL = "/api/v1/chatbot/conversations"

AUTH_URL = "/api/v1/auth"

COMPLAINT_URL = "/api/v1/complaints"

TEST_SESSION_ID = "12345678-1234-4234-8234-123456789012"


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================


def auth_headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def citizen_headers(citizen_token):

    return auth_headers(citizen_token)


@pytest.fixture
def admin_headers(admin_token):

    return auth_headers(admin_token)


@pytest.fixture
def other_citizen_headers(auth_client):

    payload = {
        "name": "Second Chatbot Citizen",
        "email": "chatbot_second@example.com",
        "phone": "9876546001",
        "password": "ChatbotSecond#2026"
    }

    response = auth_client.post(
        f"{AUTH_URL}/register",
        json=payload
    )

    assert response.status_code == 201, response.text

    response = auth_client.post(
        f"{AUTH_URL}/login",
        data={
            "username": payload["email"],
            "password": payload["password"]
        }
    )

    assert response.status_code == 200, response.text

    return auth_headers(
        response.json()["access_token"]
    )


@pytest.fixture
def officer_headers(
    auth_client,
    test_session_factory
):

    password = "ChatbotOfficer#2026"

    with test_session_factory() as db:

        officer = User(
            name="Chatbot Test Officer",
            email="chatbot_officer@example.com",
            phone="9876546002",
            password_hash=hash_password(password),
            role="officer",
            department_id=1,
            is_active=True
        )

        db.add(officer)
        db.commit()

    response = auth_client.post(
        f"{AUTH_URL}/login",
        data={
            "username": "chatbot_officer@example.com",
            "password": password
        }
    )

    assert response.status_code == 200, response.text

    return auth_headers(
        response.json()["access_token"]
    )


# ==========================================
# CHATBOT REQUEST HELPERS
# ==========================================


def start_conversation(client, headers):

    response = client.post(
        BASE_URL,
        json={},
        headers=headers
    )

    assert response.status_code == 201, response.text

    return response.json()


def send_message(
    client,
    session_id,
    message,
    headers
):

    return client.post(
        f"{BASE_URL}/{session_id}/messages",
        json={"message": message},
        headers=headers
    )


def prepare_confirmation(client, headers):

    conversation = start_conversation(
        client,
        headers
    )

    session_id = conversation["session_id"]

    messages = [
        "Report a pothole",
        "Large pothole on main road",
        "A large pothole is causing inconvenience "
        "to vehicles and pedestrians.",
        "Fictional Main Road, Bengaluru"
    ]

    for message in messages:

        response = send_message(
            client,
            session_id,
            message,
            headers
        )

        assert response.status_code == 200, (
            response.text
        )

    assert response.json()["state"] == "confirming"

    assert response.json()["requires_confirmation"]

    return session_id


@pytest.fixture
def conversation(
    auth_client,
    citizen_headers
):

    return start_conversation(
        auth_client,
        citizen_headers
    )


@pytest.fixture
def submitted_complaint(
    auth_client,
    citizen_headers
):

    session_id = prepare_confirmation(
        auth_client,
        citizen_headers
    )

    response = send_message(
        auth_client,
        session_id,
        "yes",
        citizen_headers
    )

    assert response.status_code == 200, response.text

    assert response.json()["state"] == "completed"

    return response.json()


# ==========================================
# TESTS 1-12
# AUTHENTICATION AND ROLE PROTECTION
# ==========================================


PROTECTED_ENDPOINTS = [
    ("POST", "", {}),

    ("GET", f"/{TEST_SESSION_ID}", None),

    (
        "POST",
        f"/{TEST_SESSION_ID}/messages",
        {"message": "Hello"}
    ),

    (
        "GET",
        f"/{TEST_SESSION_ID}/messages",
        None
    )
]


@pytest.mark.parametrize(
    "method,path,payload",
    PROTECTED_ENDPOINTS
)
@pytest.mark.parametrize(
    "actor,expected_status",
    [
        ("anonymous", 401),
        ("admin", 403),
        ("officer", 403)
    ]
)
def test_chatbot_access_restricted(
    auth_client,
    request,
    method,
    path,
    payload,
    actor,
    expected_status
):

    if actor == "anonymous":
        headers = {}

    else:
        headers = request.getfixturevalue(
            f"{actor}_headers"
        )

    response = auth_client.request(
        method,
        f"{BASE_URL}{path}",
        json=payload,
        headers=headers
    )

    assert response.status_code == expected_status


# ==========================================
# TESTS 13-15
# CONVERSATION OWNERSHIP
# ==========================================


@pytest.mark.parametrize(
    "operation",
    [
        "details",
        "history",
        "send"
    ]
)
def test_cross_citizen_access_denied(
    auth_client,
    conversation,
    other_citizen_headers,
    operation
):

    session_id = conversation["session_id"]

    if operation == "details":

        response = auth_client.get(
            f"{BASE_URL}/{session_id}",
            headers=other_citizen_headers
        )

    elif operation == "history":

        response = auth_client.get(
            f"{BASE_URL}/{session_id}/messages",
            headers=other_citizen_headers
        )

    else:

        response = send_message(
            auth_client,
            session_id,
            "Report a pothole",
            other_citizen_headers
        )

    assert response.status_code == 404


# ==========================================
# TEST 16
# START CONVERSATION
# ==========================================


def test_start_chatbot_conversation(conversation):

    assert conversation["state"] == "active"

    assert conversation["intent"] == "unknown"

    assert conversation["complaint_id"] is None

    assert len(conversation["session_id"]) == 36


# ==========================================
# TEST 17
# RETRIEVE CONVERSATION STATE
# ==========================================


def test_get_conversation_state(
    auth_client,
    citizen_headers,
    conversation
):

    session_id = conversation["session_id"]

    response = send_message(
        auth_client,
        session_id,
        "Report garbage",
        citizen_headers
    )

    assert response.status_code == 200

    response = auth_client.get(
        f"{BASE_URL}/{session_id}",
        headers=citizen_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["state"] == "collecting"

    assert result["intent"] == "register_complaint"

    assert result["collected_data"]["category"] == (
        "garbage"
    )


# ==========================================
# TEST 18
# MESSAGE HISTORY
# ==========================================


def test_conversation_message_history(
    auth_client,
    citizen_headers,
    conversation
):

    session_id = conversation["session_id"]

    response = send_message(
        auth_client,
        session_id,
        "Hello",
        citizen_headers
    )

    assert response.status_code == 200

    response = auth_client.get(
        f"{BASE_URL}/{session_id}/messages",
        headers=citizen_headers
    )

    assert response.status_code == 200

    messages = response.json()["messages"]

    assert len(messages) == 3

    assert [
        message["role"]
        for message in messages
    ] == [
        "assistant",
        "user",
        "assistant"
    ]

    assert messages[1]["content"] == "Hello"


# ==========================================
# TEST 19
# COMPLETE CHATBOT REGISTRATION
# ==========================================


def test_complete_chatbot_complaint_registration(
    auth_client,
    citizen_headers,
    test_session_factory
):

    session_id = prepare_confirmation(
        auth_client,
        citizen_headers
    )

    # No complaint should exist before confirmation.

    with test_session_factory() as db:

        count = db.scalar(
            select(func.count()).select_from(
                Complaint
            )
        )

        assert count == 0

    response = send_message(
        auth_client,
        session_id,
        "yes",
        citizen_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["state"] == "completed"

    assert result["complaint_id"] is not None

    assert result["reference_id"].startswith("CIV-")

    assert result["requires_confirmation"] is False

    complaint_id = result["complaint_id"]

    # Verify the complaint using existing citizen API.

    response = auth_client.get(
        f"{COMPLAINT_URL}/{complaint_id}",
        headers=citizen_headers
    )

    assert response.status_code == 200

    complaint = response.json()

    assert complaint["category"] == "pothole"

    assert complaint["status"] == "pending"

    assert complaint["reference_id"] == (
        result["reference_id"]
    )

    # Verify persisted database records.

    with test_session_factory() as db:

        saved = db.get(
            Complaint,
            complaint_id
        )

        assert saved is not None

        conversation_record = db.scalar(
            select(Conversation).where(
                Conversation.session_id == session_id
            )
        )

        assert conversation_record.complaint_id == (
            complaint_id
        )

        assert conversation_record.state == (
            "completed"
        )

        assert conversation_record.citizen_id == (
            saved.citizen_id
        )

        history_count = db.scalar(
            select(func.count())
            .select_from(ComplaintStatusHistory)
            .where(
                ComplaintStatusHistory.complaint_id
                == complaint_id
            )
        )

        assert history_count == 1

        message_count = db.scalar(
            select(func.count())
            .select_from(ConversationMessage)
            .where(
                ConversationMessage.conversation_id
                == conversation_record.id
            )
        )

        assert message_count == 11


# ==========================================
# TEST 20
# CANCEL COMPLAINT REGISTRATION
# ==========================================


def test_cancel_chatbot_registration(
    auth_client,
    citizen_headers,
    test_session_factory
):

    session_id = prepare_confirmation(
        auth_client,
        citizen_headers
    )

    response = send_message(
        auth_client,
        session_id,
        "no",
        citizen_headers
    )

    assert response.status_code == 200

    assert response.json()["state"] == "cancelled"

    assert response.json()["complaint_id"] is None

    with test_session_factory() as db:

        assert db.scalar(
            select(func.count()).select_from(
                Complaint
            )
        ) == 0


# ==========================================
# TEST 21
# DUPLICATE SUBMISSION PREVENTION
# ==========================================


def test_duplicate_chatbot_submission(
    auth_client,
    citizen_headers,
    submitted_complaint,
    test_session_factory
):

    response = send_message(
        auth_client,
        submitted_complaint["session_id"],
        "yes",
        citizen_headers
    )

    assert response.status_code == 409

    with test_session_factory() as db:

        assert db.scalar(
            select(func.count()).select_from(
                Complaint
            )
        ) == 1


# ==========================================
# TEST 22
# COMPLAINT TRACKING
# ==========================================


def test_chatbot_tracks_existing_complaint(
    auth_client,
    citizen_headers,
    submitted_complaint
):

    conversation = start_conversation(
        auth_client,
        citizen_headers
    )

    session_id = conversation["session_id"]

    response = send_message(
        auth_client,
        session_id,
        "Track my complaint",
        citizen_headers
    )

    assert response.status_code == 200

    assert response.json()["state"] == "collecting"

    response = send_message(
        auth_client,
        session_id,
        submitted_complaint["reference_id"],
        citizen_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["state"] == "completed"

    assert result["intent"] == "track_complaint"

    assert result["complaint_id"] == (
        submitted_complaint["complaint_id"]
    )

    assert "pending" in result["reply"]


# ==========================================
# TEST 23
# UNAUTHORIZED COMPLAINT TRACKING
# ==========================================


def test_chatbot_cannot_track_other_complaint(
    auth_client,
    other_citizen_headers,
    submitted_complaint
):

    conversation = start_conversation(
        auth_client,
        other_citizen_headers
    )

    response = send_message(
        auth_client,
        conversation["session_id"],
        submitted_complaint["reference_id"],
        other_citizen_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["complaint_id"] is None

    assert result["reference_id"] is None

    assert "not found" in result["reply"].lower()


# ==========================================
# TESTS 24-26
# INVALID MESSAGE VALIDATION
# ==========================================


@pytest.mark.parametrize(
    "message",
    [
        "",
        "     ",
        "x" * 2001
    ]
)
def test_invalid_chatbot_message(
    auth_client,
    citizen_headers,
    conversation,
    message
):

    response = send_message(
        auth_client,
        conversation["session_id"],
        message,
        citizen_headers
    )

    assert response.status_code == 422


# ==========================================
# TEST 27
# MESSAGE FIELD MANIPULATION
# ==========================================


def test_chatbot_protected_message_fields(
    auth_client,
    citizen_headers,
    conversation
):

    session_id = conversation["session_id"]

    response = auth_client.post(
        f"{BASE_URL}/{session_id}/messages",
        headers=citizen_headers,
        json={
            "message": "Report a pothole",
            "citizen_id": 999999,
            "state": "completed"
        }
    )

    assert response.status_code == 422


# ==========================================
# TEST 28
# INVALID SESSION IDENTIFIER
# ==========================================


def test_invalid_chatbot_session_identifier(
    auth_client,
    citizen_headers
):

    response = auth_client.get(
        f"{BASE_URL}/invalid-session",
        headers=citizen_headers
    )

    assert response.status_code == 422


# ==========================================
# TEST 29
# MISSING CONVERSATION
# ==========================================


def test_missing_chatbot_conversation(
    auth_client,
    citizen_headers
):

    session_id = str(uuid4())

    response = auth_client.get(
        f"{BASE_URL}/{session_id}",
        headers=citizen_headers
    )

    assert response.status_code == 404


# ==========================================
# TEST 30
# CONVERSATION OWNERSHIP MANIPULATION
# ==========================================


def test_conversation_start_protected_fields(
    auth_client,
    citizen_headers
):

    response = auth_client.post(
        BASE_URL,
        headers=citizen_headers,
        json={
            "citizen_id": 999999
        }
    )

    assert response.status_code == 422