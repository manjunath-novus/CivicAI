"""Shared fixtures for CivicAI authentication tests."""

import pytest

from fastapi.testclient import TestClient

from sqlalchemy.orm import sessionmaker

from backend.app.main import create_app

from backend.app.database.base import Base

from backend.app.database.connection import (
    create_database_engine
)

from backend.app.database.session import get_db

from backend.app.models import Department, User

from backend.app.core.security import hash_password


# ==========================================
# TEMPORARY TEST DATABASE
# ==========================================


@pytest.fixture
def test_session_factory(tmp_path):

    """Create an isolated SQLite database for each test."""

    database_path = tmp_path / "test_civicai.db"

    database_url = (
        f"sqlite:///{database_path.as_posix()}"
    )

    engine = create_database_engine(
        database_url
    )

    TestingSessionLocal = sessionmaker(

        bind=engine,

        autoflush=False,

        expire_on_commit=False
    )

    Base.metadata.create_all(
        bind=engine
    )

    # Insert initial test records.

    with TestingSessionLocal() as db:

        department = Department(

            name="Road Maintenance",

            description="Road repairs and potholes",

            is_active=True
        )

        db.add(department)

        admin = User(

            name="Test Administrator",

            email="admin@example.com",

            phone="9999999999",

            password_hash=hash_password(
                "TestAdmin#2026"
            ),

            role="admin",

            is_active=True
        )

        db.add(admin)

        db.commit()

    try:

        yield TestingSessionLocal

    finally:

        engine.dispose()


# ==========================================
# FASTAPI TEST CLIENT
# ==========================================


@pytest.fixture
def auth_client(test_session_factory):

    """Create a FastAPI client using the test database."""

    app = create_app()

    def override_get_db():

        db = test_session_factory()

        try:

            yield db

        except Exception:

            db.rollback()

            raise

        finally:

            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as client:

            yield client

    finally:

        app.dependency_overrides.clear()


# ==========================================
# TEST CITIZEN DATA
# ==========================================


@pytest.fixture
def citizen_data():

    """Return valid citizen registration data."""

    return {

        "name": "Test Citizen",

        "email": "citizen@example.com",

        "phone": "9876543210",

        "password": "TestCitizen#2026"
    }


# ==========================================
# CITIZEN ACCESS TOKEN
# ==========================================


@pytest.fixture
def citizen_token(
    auth_client,
    citizen_data
):

    """Register a citizen and return an access token."""

    response = auth_client.post(

        "/api/v1/auth/register",

        json=citizen_data
    )

    assert response.status_code == 201

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": citizen_data["email"],

            "password": citizen_data["password"]
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]


# ==========================================
# ADMINISTRATOR ACCESS TOKEN
# ==========================================


@pytest.fixture
def admin_token(auth_client):

    """Return an authenticated administrator token."""

    response = auth_client.post(

        "/api/v1/auth/login",

        data={

            "username": "admin@example.com",

            "password": "TestAdmin#2026"
        }
    )

    assert response.status_code == 200

    return response.json()["access_token"]