import re

import pytest

from fastapi import FastAPI, HTTPException, Request

from fastapi.testclient import TestClient

from backend.app.core.security_middleware import (
    SecurityMiddleware,
)


@pytest.fixture
def client():

    app = FastAPI()

    app.add_middleware(
        SecurityMiddleware,
        max_json_body_bytes=128,
    )

    @app.get("/api/v1/protected")
    async def protected(request: Request):

        return {
            "request_id": request.state.request_id,
        }

    @app.post("/api/v1/echo")
    async def echo(request: Request):

        return await request.json()

    @app.post("/api/v1/raw")
    async def raw(request: Request):

        body = await request.body()

        return {
            "size": len(body),
        }

    @app.get("/api/v1/forbidden")
    async def forbidden():

        raise HTTPException(
            status_code=403,
            detail="Forbidden",
        )

    @app.get("/")
    async def root():

        return {
            "message": "CivicAI",
        }

    with TestClient(app) as test_client:

        yield test_client


def test_security_headers_are_present(client):

    response = client.get(
        "/api/v1/protected"
    )

    assert response.status_code == 200

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers[
        "x-frame-options"
    ] == "DENY"

    assert response.headers[
        "referrer-policy"
    ] == "no-referrer"


def test_api_responses_disable_caching(client):

    response = client.get(
        "/api/v1/protected"
    )

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_non_api_response_is_not_forced_no_store(
    client,
):

    response = client.get("/")

    assert response.headers.get(
        "cache-control"
    ) != "no-store"


def test_request_id_is_generated(client):

    response = client.get(
        "/api/v1/protected"
    )

    request_id = response.headers[
        "x-request-id"
    ]

    assert re.fullmatch(
        r"[a-f0-9]{32}",
        request_id,
    )

    assert response.json()[
        "request_id"
    ] == request_id


def test_request_ids_are_unique(client):

    first = client.get(
        "/api/v1/protected"
    )

    second = client.get(
        "/api/v1/protected"
    )

    assert first.headers[
        "x-request-id"
    ] != second.headers[
        "x-request-id"
    ]


def test_valid_request_id_is_preserved(client):

    response = client.get(
        "/api/v1/protected",

        headers={
            "X-Request-ID": "integration-request-123",
        },
    )

    assert response.headers[
        "x-request-id"
    ] == "integration-request-123"


@pytest.mark.parametrize(
    "invalid_request_id",
    [
        "invalid request id",
        "invalid/request/id",
        "a" * 65,
    ],
)
def test_invalid_request_id_is_replaced(
    client,
    invalid_request_id,
):

    response = client.get(
        "/api/v1/protected",

        headers={
            "X-Request-ID": invalid_request_id,
        },
    )

    assert response.headers[
        "x-request-id"
    ] != invalid_request_id

    assert re.fullmatch(
        r"[a-f0-9]{32}",
        response.headers["x-request-id"],
    )


def test_small_json_body_is_preserved(client):

    payload = {
        "message": "CivicAI integration test",
    }

    response = client.post(
        "/api/v1/echo",
        json=payload,
    )

    assert response.status_code == 200

    assert response.json() == payload


def test_oversized_json_request_is_rejected(client):

    response = client.post(
        "/api/v1/echo",

        json={
            "message": "x" * 256,
        },
    )

    assert response.status_code == 413

    assert response.json()[
        "error"
    ]["code"] == "PAYLOAD_TOO_LARGE"


def test_exact_json_body_limit_is_accepted(client):

    body = b'{"value":"' + b"x" * 116 + b'"}'

    assert len(body) == 128

    response = client.post(
        "/api/v1/echo",

        content=body,

        headers={
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200


def test_json_body_one_byte_over_limit_is_rejected(
    client,
):

    body = b'{"value":"' + b"x" * 117 + b'"}'

    assert len(body) == 129

    response = client.post(
        "/api/v1/echo",

        content=body,

        headers={
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 413


def test_streamed_oversized_json_is_rejected(client):

    def chunks():

        yield b'{"value":"'

        yield b"x" * 80

        yield b"x" * 80

        yield b'"}'

    response = client.post(
        "/api/v1/echo",

        content=chunks(),

        headers={
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 413


def test_json_limit_does_not_apply_to_other_media(
    client,
):

    response = client.post(
        "/api/v1/raw",

        content=b"x" * 256,

        headers={
            "Content-Type": "application/octet-stream",
        },
    )

    assert response.status_code == 200

    assert response.json()["size"] == 256


def test_security_headers_are_applied_to_http_errors(
    client,
):

    response = client.get(
        "/api/v1/forbidden"
    )

    assert response.status_code == 403

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers[
        "cache-control"
    ] == "no-store"

    assert response.headers.get(
        "x-request-id"
    )


def test_rejected_request_has_security_headers(
    client,
):

    response = client.post(
        "/api/v1/echo",

        json={
            "message": "x" * 256,
        },
    )

    assert response.status_code == 413

    assert response.headers[
        "cache-control"
    ] == "no-store"

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers.get(
        "x-request-id"
    )