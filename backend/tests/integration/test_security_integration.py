import base64
import json

import pytest

from sqlalchemy import select

from backend.app.models import User

from .conftest import (
    API,
    TEST_PASSWORD,
)


def encode_jwt_segment(value):

    encoded = json.dumps(
        value,
        separators=(",", ":"),
    ).encode("utf-8")

    return (
        base64.urlsafe_b64encode(encoded)
        .decode("ascii")
        .rstrip("=")
    )


def decode_jwt_segment(value):

    padding = "=" * (
        (-len(value)) % 4
    )

    decoded = base64.urlsafe_b64decode(
        value + padding
    )

    return json.loads(decoded)


def test_authenticated_api_response_is_not_cached(
    client,
    actors,
):

    response = client.get(
        f"{API}/auth/me",

        headers=actors["citizen"].headers,
    )

    assert response.status_code == 200

    assert response.headers[
        "cache-control"
    ] == "no-store"

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers.get(
        "x-request-id"
    )


def test_login_response_is_not_cached(
    client,
    actors,
):

    response = client.post(
        f"{API}/auth/login",

        data={
            "username": actors["citizen"].email,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 200

    assert response.headers[
        "cache-control"
    ] == "no-store"

    assert response.json()["access_token"]


def test_unauthenticated_api_response_is_not_cached(
    client,
):

    response = client.get(
        f"{API}/notifications"
    )

    assert response.status_code == 401

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_oversized_complaint_request_is_rejected(
    client,
    actors,
    complaint_payload,
):

    payload = {
        **complaint_payload,

        "description": "x" * (70 * 1024),
    }

    response = client.post(
        f"{API}/complaints",

        headers=actors["citizen"].headers,

        json=payload,
    )

    assert response.status_code == 413, (
        response.text
    )

    assert response.json()[
        "error"
    ]["code"] == "PAYLOAD_TOO_LARGE"


def test_tampered_jwt_signature_is_rejected(
    client,
    actors,
):

    token = actors["citizen"].token

    header, payload, signature = (
        token.split(".")
    )

    replacement = (
        "A" if signature[0] != "A" else "B"
    )

    tampered_signature = (
        replacement + signature[1:]
    )

    tampered_token = (
        f"{header}.{payload}.{tampered_signature}"
    )

    response = client.get(
        f"{API}/auth/me",

        headers={
            "Authorization": (
                f"Bearer {tampered_token}"
            ),
        },
    )

    assert response.status_code == 401, (
        response.text
    )


def test_modified_jwt_role_is_rejected(
    client,
    actors,
):

    token = actors["citizen"].token

    header, payload, signature = (
        token.split(".")
    )

    claims = decode_jwt_segment(
        payload
    )

    claims["role"] = "admin"

    modified_payload = encode_jwt_segment(
        claims
    )

    tampered_token = (
        f"{header}.{modified_payload}.{signature}"
    )

    response = client.get(
        f"{API}/admin/analytics/overview",

        headers={
            "Authorization": (
                f"Bearer {tampered_token}"
            ),
        },
    )

    assert response.status_code == 401, (
        response.text
    )


def test_unsigned_jwt_is_rejected(
    client,
    actors,
):

    token = actors["citizen"].token

    _, payload, _ = token.split(".")

    unsigned_header = encode_jwt_segment({
        "alg": "none",
        "typ": "JWT",
    })

    unsigned_token = (
        f"{unsigned_header}.{payload}."
    )

    response = client.get(
        f"{API}/auth/me",

        headers={
            "Authorization": (
                f"Bearer {unsigned_token}"
            ),
        },
    )

    assert response.status_code == 401, (
        response.text
    )


def test_deactivated_account_cannot_use_existing_token(
    client,
    actors,
    session_factory,
):

    actor = actors["citizen"]

    with session_factory() as db:

        user = db.get(
            User,
            actor.id,
        )

        assert user is not None

        user.is_active = False

        db.commit()

    response = client.get(
        f"{API}/notifications",

        headers=actor.headers,
    )

    assert response.status_code in (401, 403), (
        response.text
    )


@pytest.mark.parametrize(
    "role",
    [
        "admin",
        "officer",
    ],
)
def test_public_registration_cannot_grant_privileged_role(
    client,
    session_factory,
    role,
):

    email = "escalation@example.com"

    response = client.post(
        f"{API}/auth/register",

        json={
            "name": "Privilege Escalation Test",
            "email": email,
            "phone": "9000000091",
            "password": TEST_PASSWORD,
            "role": role,
            "is_active": True,
        },
    )

    with session_factory() as db:

        stored = db.scalar(
            select(User).where(
                User.email == email
            )
        )

        if response.status_code == 422:

            assert stored is None

        else:

            assert response.status_code in (
                200,
                201,
            ), response.text

            assert stored is not None

            assert stored.role == "citizen"

    if response.status_code in (200, 201):

        login = client.post(
            f"{API}/auth/login",

            data={
                "username": email,
                "password": TEST_PASSWORD,
            },
        )

        assert login.status_code == 200

        token = login.json()["access_token"]

        protected = client.get(
            f"{API}/admin/analytics/overview",

            headers={
                "Authorization": f"Bearer {token}",
            },
        )

        assert protected.status_code == 403


def test_citizen_cannot_read_admin_user_directory(
    client,
    actors,
):

    response = client.get(
        f"{API}/admin/users",

        headers=actors["citizen"].headers,
    )

    assert response.status_code == 403, (
        response.text
    )


def test_officer_cannot_create_department(
    client,
    actors,
):

    response = client.post(
        f"{API}/admin/departments",

        headers=actors["officer"].headers,

        json={
            "name": "Unauthorized Department",

            "description": (
                "This department must not be created."
            ),
        },
    )

    assert response.status_code == 403, (
        response.text
    )