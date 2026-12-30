from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    APP_NAME: str = "CivicAI"

    APP_VERSION: str = "0.2.0"

    APP_DESCRIPTION: str = (
        "AI-Powered Municipal Grievance Management System"
    )

    ENVIRONMENT: Literal[
        "development", "testing", "production"
    ] = "development"

    DEBUG: bool = False

    API_V1_PREFIX: str = "/api/v1"

    LOG_LEVEL: Literal[
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    ] = "INFO"

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]

    DATABASE_URL: str = (
        f"sqlite:///{(BASE_DIR / 'civicai.db').as_posix()}"
    )

    JWT_SECRET_KEY: SecretStr

    JWT_ALGORITHM: Literal["HS256"] = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        gt=0,
        le=1440
    )

    JWT_ISSUER: str = "civicai"

    JWT_AUDIENCE: str = "civicai-api"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:

    settings = Settings()

    secret = settings.JWT_SECRET_KEY.get_secret_value()

    # Padding must not count toward the minimum signing secret length.
    # Do not modify the actual secret used to sign or verify tokens.
    if len(secret.strip()) < 32:
        raise ValueError(
            "JWT_SECRET_KEY must contain at least 32 characters "
            "excluding leading and trailing whitespace."
        )

    if settings.ENVIRONMENT == "production":
        if settings.DEBUG:
            raise ValueError("DEBUG must be false in production.")

        if "*" in settings.CORS_ORIGINS:
            raise ValueError(
                "CORS_ORIGINS must list explicit origins in production."
            )

    return settings
