from sqlalchemy import select

from backend.app.models import User

from .conftest import (
    API,
    TEST_PASSWORD,
    register_user,
    login_user,
)


def test_registration_and_real_jwt_authentication(
    client,
    session_factory,
):

    email = "registration@example.com"

    register_user(
        client,
        name="Registration Test",
        email=email,
        phone="9000000010",
    )

    token = login_user(client, email)

    response = client.get(
        f"{API}/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    user = response.json()

    assert user["email"] == email

    assert user["role"] == "citizen"

    assert "password" not in user

    assert "password_hash" not in user

    with session_factory() as db:

        stored = db.scalar(
            select(User).where(
                User.email == email
            )
        )

        assert stored is not None

        assert stored.is_active


def test_login_rejects_wrong_password(client):

    email = "wrong-password@example.com"

    register_user(
        client,
        name="Password Test",
        email=email,
        phone="9000000011",
    )

    response = client.post(
        f"{API}/auth/login",
        data={
            "username": email,
            "password": "Incorrect-Password-123!",
        },
    )

    assert response.status_code == 401


def test_duplicate_registration_is_rejected(client):

    payload = {
        "name": "Duplicate Account",
        "email": "duplicate@example.com",
        "phone": "9000000012",
        "password": TEST_PASSWORD,
    }

    first = client.post(
        f"{API}/auth/register",
        json=payload,
    )

    assert first.status_code in (200, 201)

    second = client.post(
        f"{API}/auth/register",
        json=payload,
    )

    assert second.status_code == 409


def test_protected_endpoint_requires_authentication(
    client,
):

    response = client.get(
        f"{API}/complaints"
    )

    assert response.status_code == 401


def test_invalid_jwt_is_rejected(client):

    response = client.get(
        f"{API}/auth/me",
        headers={
            "Authorization": "Bearer invalid.jwt.token",
        },
    )

    assert response.status_code == 401


def test_citizen_cannot_access_admin_analytics(
    client,
    actors,
):

    response = client.get(
        f"{API}/admin/analytics/overview",
        headers=actors["citizen"].headers,
    )

    assert response.status_code == 403


def test_officer_cannot_access_admin_analytics(
    client,
    actors,
):

    response = client.get(
        f"{API}/admin/analytics/overview",
        headers=actors["officer"].headers,
    )

    assert response.status_code == 403