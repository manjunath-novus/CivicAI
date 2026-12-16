import logging

import pytest

from fastapi import FastAPI, HTTPException

from fastapi.testclient import TestClient

from backend.app.core import security_middleware

from backend.app.core.security_middleware import (
    SecurityMiddleware,
)


LOGGER_NAME = (
    "backend.app.core.security_middleware"
)


@pytest.fixture
def client():

    app = FastAPI()

    app.add_middleware(
        SecurityMiddleware,
        max_json_body_bytes=128,
    )

    @app.get("/api/v1/test")
    def success():

        return {
            "status": "ok",
        }

    @app.get("/api/v1/forbidden")
    def forbidden():

        raise HTTPException(
            status_code=403,
            detail="Forbidden",
        )

    @app.post("/api/v1/test")
    def accept():

        return {
            "status": "ok",
        }

    with TestClient(app) as test_client:

        yield test_client


def set_elapsed_time(
    monkeypatch,
    duration_ms,
):

    values = iter([
        100.0,

        100.0 + duration_ms / 1000,
    ])

    monkeypatch.setattr(
        security_middleware,
        "perf_counter",
        lambda: next(values),
    )


def test_successful_request_logs_duration(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        25.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.get(
            "/api/v1/test"
        )

    assert response.status_code == 200

    assert "duration_ms=25.00" in caplog.text

    assert "status=200" in caplog.text


def test_slow_request_is_logged_as_warning(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        1500.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.get(
            "/api/v1/test"
        )

    assert response.status_code == 200

    records = [
        record

        for record in caplog.records

        if record.name == LOGGER_NAME
    ]

    assert any(
        record.levelno == logging.WARNING

        and "duration_ms=1500.00"
        in record.getMessage()

        for record in records
    )


def test_fast_request_uses_info_level(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        100.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        client.get("/api/v1/test")

    records = [
        record

        for record in caplog.records

        if record.name == LOGGER_NAME
    ]

    assert any(
        record.levelno == logging.INFO

        and "duration_ms=100.00"
        in record.getMessage()

        for record in records
    )


def test_http_error_is_included_in_timing_logs(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        40.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.get(
            "/api/v1/forbidden"
        )

    assert response.status_code == 403

    assert "status=403" in caplog.text

    assert "duration_ms=40.00" in caplog.text


def test_oversized_request_is_included_in_timing_logs(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        10.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.post(
            "/api/v1/test",

            json={
                "message": "x" * 200,
            },
        )

    assert response.status_code == 413

    assert "status=413" in caplog.text

    assert "duration_ms=10.00" in caplog.text


def test_request_id_matches_response_and_logs(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        30.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.get(
            "/api/v1/test",

            headers={
                "X-Request-ID": "timing-test-123",
            },
        )

    assert response.headers[
        "x-request-id"
    ] == "timing-test-123"

    assert (
        "request_id=timing-test-123"
        in caplog.text
    )


def test_sensitive_request_data_is_not_logged(
    client,
    monkeypatch,
    caplog,
):

    set_elapsed_time(
        monkeypatch,
        20.0,
    )

    with caplog.at_level(
        logging.INFO,
        logger=LOGGER_NAME,
    ):

        response = client.get(
            "/api/v1/test",

            params={
                "private": "sensitive-query-marker",
            },

            headers={
                "Authorization": (
                    "Bearer sensitive-token-marker"
                ),
            },
        )

    assert response.status_code == 200

    middleware_messages = " ".join(
        record.getMessage()

        for record in caplog.records

        if record.name == LOGGER_NAME
    )

    assert (
        "sensitive-query-marker"
        not in middleware_messages
    )

    assert (
        "sensitive-token-marker"
        not in middleware_messages
    )