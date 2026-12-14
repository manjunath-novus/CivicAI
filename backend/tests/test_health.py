import pytest

from fastapi.testclient import TestClient

from backend.app.main import create_app

from backend.app.core.config import get_settings

from backend.app.core.exceptions import (
    ResourceNotFoundException
)


@pytest.fixture
def client():

    app = create_app()

    with TestClient(app) as test_client:

        yield test_client


def test_root_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True

    assert data["message"] == "Welcome to CivicAI"


def test_health_endpoint(client):

    prefix = get_settings().API_V1_PREFIX

    response = client.get(f"{prefix}/health")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True

    assert data["status"] == "healthy"

    assert data["application"] == get_settings().APP_NAME


def test_application_info(client):

    prefix = get_settings().API_V1_PREFIX

    response = client.get(f"{prefix}/info")

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == get_settings().APP_NAME

    assert data["version"] == get_settings().APP_VERSION


def test_health_timestamp(client):

    prefix = get_settings().API_V1_PREFIX

    response = client.get(f"{prefix}/health")

    assert "timestamp" in response.json()


def test_invalid_endpoint(client):

    response = client.get("/invalid-endpoint")

    assert response.status_code == 404

    data = response.json()

    assert data["success"] is False

    assert data["error"]["code"] == "HTTP_404"


def test_swagger_documentation(client):

    response = client.get("/docs")

    assert response.status_code == 200


def test_redoc_documentation(client):

    response = client.get("/redoc")

    assert response.status_code == 200


def test_openapi_schema(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    data = response.json()

    assert data["info"]["title"] == get_settings().APP_NAME


def test_custom_exception():

    app = create_app()

    @app.get("/test-exception")
    def raise_exception():

        raise ResourceNotFoundException(
            "Test resource not found"
        )

    with TestClient(app) as client:

        response = client.get("/test-exception")

        assert response.status_code == 404

        assert (
            response.json()["error"]["code"]
            == "RESOURCE_NOT_FOUND"
        )