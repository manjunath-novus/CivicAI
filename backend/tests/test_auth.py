"""Automated tests for CivicAI authentication and authorization."""

from datetime import datetime, timedelta, timezone

import jwt

from backend.app.core.config import get_settings

from backend.app.core.security import (
    hash_password,
    verify_password,
    decode_access_token
)

from backend.app.repositories import UserRepository


# ==========================================
# HELPER FUNCTION
# ==========================================


def auth_headers(token: str) -> dict[str, str]:

    """Create authorization headers for protected endpoints."""

    return {

        "Authorization": f"Bearer {token}"
    }


# ==========================================
# PASSWORD SECURITY TESTS
# ==========================================


# Test 1

def test_password_hashing():

    password = "TestPassword#2026"

    hashed = hash_password(password)

    assert hashed != password

    assert hashed.startswith("$argon2id$")

    assert verify_password(password, hashed) is True

    assert hash_password(password) != hashed


# Test 2

def test_incorrect_password():

    hashed = hash_password(
        "TestPassword#2026"
    )

    assert verify_password(

        "WrongPassword",

        hashed

    ) is False


# ==========================================
# CITIZEN REGISTRATION TESTS
# ==========================================


# Test 3

def test_register_citizen(
    auth_client,
    citizen_data
):

    response = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == citizen_data["name"]

    assert data["email"] == citizen_data["email"]

    assert data["role"] == "citizen"

    assert data["is_active"] is True

    assert data["department_id"] is None


# Test 4

def test_duplicate_email(
    auth_client,
    citizen_data
):

    first = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert first.status_code == 201

    duplicate = {

        **citizen_data,

        "phone": "9876543211"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=duplicate
    )

    assert response.status_code == 409


# Test 5

def test_duplicate_phone(
    auth_client,
    citizen_data
):

    first = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert first.status_code == 201

    duplicate = {

        **citizen_data,

        "email": "another@example.com"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=duplicate
    )

    assert response.status_code == 409


# Test 6

def test_invalid_email(
    auth_client,
    citizen_data
):

    data = {

        **citizen_data,

        "email": "invalid-email"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=data
    )

    assert response.status_code == 422


# Test 7

def test_invalid_phone(
    auth_client,
    citizen_data
):

    data = {

        **citizen_data,

        "phone": "12345"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=data
    )

    assert response.status_code == 422


# Test 8

def test_short_password(
    auth_client,
    citizen_data
):

    data = {

        **citizen_data,

        "password": "abc123"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=data
    )

    assert response.status_code == 422


# Test 9

def test_role_escalation_rejected(
    auth_client,
    citizen_data
):

    data = {

        **citizen_data,

        "role": "admin"
    }

    response = auth_client.post(

        "/api/v1/auth/register",

        json=data
    )

    assert response.status_code == 422


# Test 10

def test_password_not_exposed(
    auth_client,
    citizen_data
):

    response = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert response.status_code == 201

    data = response.json()

    assert "password" not in data

    assert "password_hash" not in data


# ==========================================
# LOGIN TESTS
# ==========================================


# Test 11

def test_successful_login(
    auth_client,
    citizen_data
):

    registration = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert registration.status_code == 201

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": citizen_data["email"],

            "password": citizen_data["password"]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]

    assert data["token_type"] == "bearer"

    assert data["expires_in"] == (
        get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    assert decode_access_token(

        data["access_token"]

    ) == registration.json()["id"]


# Test 12

def test_login_nonexistent_user(auth_client):

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": "unknown@example.com",

            "password": "UnknownPassword#2026"
        }
    )

    assert response.status_code == 401


# Test 13

def test_login_wrong_password(
    auth_client,
    citizen_data
):

    registration = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert registration.status_code == 201

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": citizen_data["email"],

            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


# ==========================================
# JWT AUTHENTICATION TESTS
# ==========================================


# Test 14

def test_authenticated_profile(
    auth_client,
    citizen_token,
    citizen_data
):

    response = auth_client.get(

        "/api/v1/auth/me",

        headers=auth_headers(citizen_token)
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == citizen_data["email"]

    assert data["role"] == "citizen"

    assert "password_hash" not in data


# Test 15

def test_profile_without_token(auth_client):

    response = auth_client.get(
        "/api/v1/auth/me"
    )

    assert response.status_code == 401

    assert response.headers.get(
        "WWW-Authenticate"
    ) == "Bearer"


# Test 16

def test_invalid_token(auth_client):

    response = auth_client.get(

        "/api/v1/auth/me",

        headers=auth_headers("invalid-token")
    )

    assert response.status_code == 401


# Test 17

def test_expired_token(
    auth_client,
    citizen_token
):

    settings = get_settings()

    now = datetime.now(timezone.utc)

    expired_token = jwt.encode(

        {

            "sub": str(
                decode_access_token(citizen_token)
            ),

            "iat": now - timedelta(hours=2),

            "exp": now - timedelta(hours=1),

            "iss": settings.JWT_ISSUER,

            "aud": settings.JWT_AUDIENCE,

            "jti": "expired-test-token",

            "type": "access"
        },

        settings.JWT_SECRET_KEY.get_secret_value(),

        algorithm=settings.JWT_ALGORITHM
    )

    response = auth_client.get(

        "/api/v1/auth/me",

        headers=auth_headers(expired_token)
    )

    assert response.status_code == 401


# ==========================================
# ADMINISTRATOR AUTHORIZATION TESTS
# ==========================================


# Test 18

def test_citizen_cannot_access_admin_dashboard(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        "/api/v1/admin/dashboard",

        headers=auth_headers(citizen_token)
    )

    assert response.status_code == 403


# Test 19

def test_admin_dashboard(
    auth_client,
    admin_token
):

    response = auth_client.get(

        "/api/v1/admin/dashboard",

        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    assert response.json()["role"] == "admin"


# Test 20

def test_admin_list_users(
    auth_client,
    admin_token,
    citizen_token
):

    response = auth_client.get(

        "/api/v1/admin/users",

        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    users = response.json()

    assert len(users) == 2

    roles = {

        user["role"]

        for user in users
    }

    assert roles == {"admin", "citizen"}

    for user in users:

        assert "password" not in user

        assert "password_hash" not in user


# ==========================================
# DEPARTMENT MANAGEMENT TESTS
# ==========================================


# Test 21

def test_list_departments(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        "/api/v1/departments",

        headers=auth_headers(citizen_token)
    )

    assert response.status_code == 200

    departments = response.json()

    assert len(departments) == 1

    assert departments[0]["name"] == (
        "Road Maintenance"
    )

    assert departments[0]["is_active"] is True


# Test 22

def test_admin_create_department(
    auth_client,
    admin_token
):

    response = auth_client.post(

        "/api/v1/admin/departments",

        headers=auth_headers(admin_token),

        json={

            "name": "Electrical",

            "description": "Streetlight maintenance"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Electrical"

    assert data["is_active"] is True


# Test 23

def test_citizen_cannot_create_department(
    auth_client,
    citizen_token
):

    response = auth_client.post(

        "/api/v1/admin/departments",

        headers=auth_headers(citizen_token),

        json={

            "name": "Electrical",

            "description": "Streetlight maintenance"
        }
    )

    assert response.status_code == 403


# ==========================================
# OFFICER MANAGEMENT TESTS
# ==========================================


# Test 24

def test_admin_create_officer(
    auth_client,
    admin_token
):

    response = auth_client.post(

        "/api/v1/admin/officers",

        headers=auth_headers(admin_token),

        json={

            "name": "Test Officer",

            "email": "officer@example.com",

            "phone": "9123456789",

            "password": "TestOfficer#2026",

            "department_id": 1
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["role"] == "officer"

    assert data["department_id"] == 1

    assert data["is_active"] is True

    assert "password_hash" not in data


# Test 25

def test_officer_invalid_department(
    auth_client,
    admin_token
):

    response = auth_client.post(

        "/api/v1/admin/officers",

        headers=auth_headers(admin_token),

        json={

            "name": "Test Officer",

            "email": "officer@example.com",

            "phone": "9123456789",

            "password": "TestOfficer#2026",

            "department_id": 999
        }
    )

    assert response.status_code == 404


# Test 26

def test_officer_dashboard_and_permissions(
    auth_client,
    admin_token
):

    creation = auth_client.post(

        "/api/v1/admin/officers",

        headers=auth_headers(admin_token),

        json={

            "name": "Test Officer",

            "email": "officer@example.com",

            "phone": "9123456789",

            "password": "TestOfficer#2026",

            "department_id": 1
        }
    )

    assert creation.status_code == 201

    login = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": "officer@example.com",

            "password": "TestOfficer#2026"
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = auth_client.get(

        "/api/v1/officers/dashboard",

        headers=auth_headers(token)
    )

    assert response.status_code == 200

    assert response.json()["role"] == "officer"

    assert response.json()["department_id"] == 1

    forbidden = auth_client.get(

        "/api/v1/admin/dashboard",

        headers=auth_headers(token)
    )

    assert forbidden.status_code == 403


# Test 27

def test_citizen_cannot_access_officer_dashboard(
    auth_client,
    citizen_token
):

    response = auth_client.get(

        "/api/v1/officers/dashboard",

        headers=auth_headers(citizen_token)
    )

    assert response.status_code == 403


# ==========================================
# DATABASE SECURITY TESTS
# ==========================================


# Test 28

def test_password_stored_as_hash(
    auth_client,
    citizen_data,
    test_session_factory
):

    response = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert response.status_code == 201

    with test_session_factory() as db:

        repository = UserRepository(db)

        user = repository.get_by_email(
            citizen_data["email"]
        )

        assert user is not None

        assert user.password_hash != (
            citizen_data["password"]
        )

        assert user.password_hash.startswith(
            "$argon2id$"
        )

        assert verify_password(

            citizen_data["password"],

            user.password_hash
        ) is True


# Test 29

def test_inactive_user_rejected(
    auth_client,
    citizen_token,
    citizen_data,
    test_session_factory
):

    with test_session_factory() as db:

        repository = UserRepository(db)

        user = repository.get_by_email(
            citizen_data["email"]
        )

        assert user is not None

        user.is_active = False

        db.commit()

    # Inactive user cannot log in again.

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": citizen_data["email"],

            "password": citizen_data["password"]
        }
    )

    assert response.status_code == 401

    # Previously issued access token must also be rejected.

    response = auth_client.get(

        "/api/v1/auth/me",

        headers=auth_headers(citizen_token)
    )

    assert response.status_code == 401