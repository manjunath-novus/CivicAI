from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from .config import get_settings


# Initialize the recommended password hashing algorithm.

password_hasher = PasswordHash.recommended()


# Dummy password hash reduces authentication timing
# differences when a user account does not exist.

DUMMY_PASSWORD_HASH = password_hasher.hash(
    "not-a-real-user-password"
)


# ==========================================
# PASSWORD SECURITY
# ==========================================


def hash_password(password: str) -> str:

    """Generate a secure password hash."""

    return password_hasher.hash(password)


def verify_password(
    password: str,
    hashed_password: str
) -> bool:

    """Verify a password against its stored hash."""

    return password_hasher.verify(
        password,
        hashed_password
    )


# ==========================================
# JWT ACCESS TOKEN GENERATION
# ==========================================


def create_access_token(user_id: int) -> str:

    """Generate a signed JWT access token."""

    if user_id <= 0:
        raise ValueError("User ID must be positive.")

    settings = get_settings()

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {

        "sub": str(user_id),

        "iat": now,

        "exp": expires_at,

        "iss": settings.JWT_ISSUER,

        "aud": settings.JWT_AUDIENCE,

        "jti": str(uuid4()),

        "type": "access"
    }

    token = jwt.encode(

        payload,

        settings.JWT_SECRET_KEY.get_secret_value(),

        algorithm=settings.JWT_ALGORITHM
    )

    return token


# ==========================================
# JWT ACCESS TOKEN VALIDATION
# ==========================================


def decode_access_token(token: str) -> int:

    """Validate a JWT and return its user ID."""

    settings = get_settings()

    payload = jwt.decode(

        token,

        settings.JWT_SECRET_KEY.get_secret_value(),

        algorithms=[settings.JWT_ALGORITHM],

        issuer=settings.JWT_ISSUER,

        audience=settings.JWT_AUDIENCE,

        options={
            "require": [
                "sub",
                "iat",
                "exp",
                "iss",
                "aud",
                "jti",
                "type"
            ]
        }
    )

    if payload.get("type") != "access":

        raise InvalidTokenError(
            "Invalid token type"
        )

    subject = payload.get("sub")

    if not isinstance(subject, str):

        raise InvalidTokenError(
            "Invalid token subject"
        )

    try:

        user_id = int(subject)

    except ValueError as error:

        raise InvalidTokenError(
            "Invalid user ID"
        ) from error

    if user_id <= 0:

        raise InvalidTokenError(
            "Invalid user ID"
        )

    return user_id