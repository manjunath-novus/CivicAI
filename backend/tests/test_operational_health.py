from unittest.mock import MagicMock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.app.api.v1.operational_health import router

from backend.app.database.session import get_db

from backend.app.core.security_middleware import (
    SecurityMiddleware,
)


@pytest.fixture
def app():

    application = FastAPI()

    application.add_middleware(
        SecurityMiddleware
    )

    application.include_router(
        router,
        prefix="/api/v1",
    )

    return application


@pytest.fixture
def client(app):

    with TestClient(app) as test_client:

        yield test_client


def test_liveness_returns_alive(client):

    response = client.get(
        "/api/v1/health/live"
    )

    assert response.status_code == 200

    assert response.json() == {
        "status": "alive",
    }


def test_liveness_does_not_access_database(
    app,
    client,
):

    def fail_database_dependency():

        pytest.fail(
            "Liveness must not access the database."
        )

    app.dependency_overrides[get_db] = (
        fail_database_dependency
    )

    response = client.get(
        "/api/v1/health/live"
    )

    assert response.status_code == 200


def test_readiness_uses_actual_database(
    app,
    client,
    tmp_path,
):

    engine = create_engine(
        f"sqlite:///{(tmp_path / 'health.db').as_posix()}",
        connect_args={
            "check_same_thread": False,
        },
    )

    def override_get_db():

        with Session(engine) as db:

            yield db

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    try:

        response = client.get(
            "/api/v1/health/ready"
        )

        assert response.status_code == 200

        assert response.json() == {
            "status": "ready",
            "checks": {
                "database": "available",
            },
        }

    finally:

        engine.dispose()


def test_database_failure_returns_service_unavailable(
    app,
    client,
):

    db = MagicMock()

    db.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        RuntimeError("Database unavailable"),
    )

    def override_get_db():

        yield db

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    response = client.get(
        "/api/v1/health/ready"
    )

    assert response.status_code == 503

    assert response.json() == {
        "status": "not_ready",
        "checks": {
            "database": "unavailable",
        },
    }

    db.execute.assert_called_once()


def test_readiness_does_not_expose_database_error(
    app,
    client,
):

    db = MagicMock()

    db.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        RuntimeError(
            "sensitive-database-error-marker"
        ),
    )

    def override_get_db():

        yield db

    app.dependency_overrides[get_db] = (
        override_get_db
    )

    response = client.get(
        "/api/v1/health/ready"
    )

    assert response.status_code == 503

    assert (
        "sensitive-database-error-marker"
        not in response.text
    )

    assert "SELECT 1" not in response.text


def test_operational_health_disables_caching(
    client,
):

    response = client.get(
        "/api/v1/health/live"
    )

    assert response.headers[
        "cache-control"
    ] == "no-store"