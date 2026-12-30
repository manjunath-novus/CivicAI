"""Startup configuration regression tests."""

import json

import pytest

from backend.app.core.config import get_settings


VALID_SECRET = "local-config-test-secret-not-for-production"


@pytest.fixture
def configure_environment(monkeypatch):
    get_settings.cache_clear()

    def configure(**overrides):
        values = {
            "JWT_SECRET_KEY": VALID_SECRET,
            "ENVIRONMENT": "production",
            "DEBUG": "false",
            "CORS_ORIGINS": json.dumps(["https://civicai.example"]),
        }
        values.update(overrides)
        for name, value in values.items():
            monkeypatch.setenv(name, value)

    try:
        yield configure
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    "secret", ["short-secret", " " * 40, "short" + " " * 40]
)
def test_rejects_short_or_whitespace_padded_jwt_secret(
    configure_environment, secret
):
    configure_environment(JWT_SECRET_KEY=secret)

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        get_settings()


def test_production_rejects_debug_mode(configure_environment):
    configure_environment(DEBUG="true")

    with pytest.raises(ValueError, match="DEBUG"):
        get_settings()


@pytest.mark.parametrize(
    "origins",
    [["*"], ["https://civicai.example", "*"]],
)
def test_production_rejects_wildcard_cors(configure_environment, origins):
    configure_environment(CORS_ORIGINS=json.dumps(origins))

    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        get_settings()


def test_production_accepts_explicit_origins_and_non_debug(
    configure_environment,
):
    configure_environment()

    settings = get_settings()

    assert settings.ENVIRONMENT == "production"
    assert settings.DEBUG is False
    assert settings.CORS_ORIGINS == ["https://civicai.example"]


def test_development_keeps_debug_and_local_cors_compatibility(
    configure_environment,
):
    configure_environment(
        ENVIRONMENT="development",
        DEBUG="true",
        CORS_ORIGINS=json.dumps(["*"]),
    )

    settings = get_settings()

    assert settings.DEBUG is True
    assert settings.CORS_ORIGINS == ["*"]


def test_preserves_signing_secret_bytes_if_valid(configure_environment):
    secret = f"  {VALID_SECRET}  "
    configure_environment(JWT_SECRET_KEY=secret)

    assert get_settings().JWT_SECRET_KEY.get_secret_value() == secret
