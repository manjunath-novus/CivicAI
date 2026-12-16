from dataclasses import dataclass

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from backend.app.main import app

from backend.app.database.base import Base
from backend.app.database.session import get_db

from backend.app.models import (
    User,
    UserRole,
    Department,
)


API = "/api/v1"

TEST_PASSWORD = "CivicAI-Test-Password-2026!"


@dataclass(frozen=True)
class TestActor:

    id: int
    email: str
    token: str

    @property
    def headers(self) -> dict[str, str]:

        return {
            "Authorization": f"Bearer {self.token}",
        }


@pytest.fixture
def session_factory(tmp_path):

    database_path = tmp_path / "integration.db"

    engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={
            "check_same_thread": False,
        },
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection,
        connection_record,
    ):

        cursor = dbapi_connection.cursor()

        cursor.execute("PRAGMA foreign_keys=ON")

        cursor.close()

    Base.metadata.create_all(bind=engine)

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        yield factory

    finally:
        engine.dispose()


@pytest.fixture
def client(session_factory, tmp_path, monkeypatch):

    # Prevent test evidence from being stored
    # inside the real development storage folder.
    monkeypatch.setenv(
        "CIVICAI_ATTACHMENT_STORAGE",
        str(tmp_path / "attachments"),
    )

    def override_get_db():

        db = session_factory()

        try:
            yield db

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    previous_overrides = (
        app.dependency_overrides.copy()
    )

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    test_client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    try:
        yield test_client

    finally:
        test_client.close()

        app.dependency_overrides.clear()

        app.dependency_overrides.update(
            previous_overrides
        )


def register_user(
    client: TestClient,
    name: str,
    email: str,
    phone: str,
):

    response = client.post(
        f"{API}/auth/register",
        json={
            "name": name,
            "email": email,
            "phone": phone,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code in (200, 201), (
        response.text
    )

    return response


def login_user(
    client: TestClient,
    email: str,
    password: str = TEST_PASSWORD,
) -> str:

    response = client.post(
        f"{API}/auth/login",
        data={
            "username": email,
            "password": password,
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    token = response.json()["access_token"]

    assert isinstance(token, str)

    assert token

    return token


@pytest.fixture
def actors(client, session_factory):

    accounts = [
        {
            "key": "citizen",
            "name": "Integration Citizen",
            "email": "citizen@example.com",
            "phone": "9000000001",
            "role": UserRole.CITIZEN,
        },
        {
            "key": "other_citizen",
            "name": "Other Citizen",
            "email": "other@example.com",
            "phone": "9000000002",
            "role": UserRole.CITIZEN,
        },
        {
            "key": "admin",
            "name": "Integration Administrator",
            "email": "admin@example.com",
            "phone": "9000000003",
            "role": UserRole.ADMIN,
        },
        {
            "key": "officer",
            "name": "Integration Officer",
            "email": "officer@example.com",
            "phone": "9000000004",
            "role": UserRole.OFFICER,
        },
        {
            "key": "other_officer",
            "name": "Other Municipal Officer",
            "email": "otherofficer@example.com",
            "phone": "9000000005",
            "role": UserRole.OFFICER,
        },
    ]

    for account in accounts:

        register_user(
            client,
            name=account["name"],
            email=account["email"],
            phone=account["phone"],
        )

    user_ids = {}

    with session_factory() as db:

        road_department = Department(
            name="Road Maintenance",
            description=(
                "Handles road infrastructure complaints."
            ),
            is_active=True,
        )

        water_department = Department(
            name="Water Supply",
            description=(
                "Handles water supply complaints."
            ),
            is_active=True,
        )

        db.add_all([
            road_department,
            water_department,
        ])

        db.flush()

        for account in accounts:

            user = db.scalar(
                select(User).where(
                    User.email == account["email"]
                )
            )

            assert user is not None

            user.role = account["role"].value

            if account["key"] == "officer":

                user.department_id = road_department.id

            elif account["key"] == "other_officer":

                user.department_id = water_department.id

            user_ids[account["key"]] = user.id

        db.commit()

    result = {}

    for account in accounts:

        result[account["key"]] = TestActor(
            id=user_ids[account["key"]],
            email=account["email"],
            token=login_user(
                client,
                account["email"],
            ),
        )

    return result


@pytest.fixture
def complaint_payload():

    return {
        "title": "Dangerous pothole on municipal road",
        "description": (
            "A large pothole has developed near the "
            "residential road and requires repair."
        ),
        "category": "pothole",
        "address": "Integration Test Main Road",
        "latitude": 12.9716,
        "longitude": 77.5946,
    }


@pytest.fixture
def create_complaint(
    client,
    actors,
    complaint_payload,
):

    def create(payload=None):

        response = client.post(
            f"{API}/complaints",
            headers=actors["citizen"].headers,
            json=(
                payload
                if payload is not None
                else complaint_payload
            ),
        )

        assert response.status_code in (200, 201), (
            response.text
        )

        return response.json()

    return create


@pytest.fixture
def registered_complaint(create_complaint):

    return create_complaint()


@pytest.fixture
def assigned_complaint(
    client,
    actors,
    registered_complaint,
):

    complaint_id = registered_complaint["id"]

    response = client.patch(
        f"{API}/admin/complaints/{complaint_id}/assign",
        headers=actors["admin"].headers,
        json={
            "officer_id": actors["officer"].id,
            "remarks": "Integration test assignment.",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    return response.json()