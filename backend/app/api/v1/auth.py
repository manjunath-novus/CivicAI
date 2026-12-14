from fastapi import APIRouter, Depends, status

from fastapi.security import OAuth2PasswordRequestForm

from ...schemas.user import (
    UserCreate,
    UserResponse
)

from ...schemas.auth import TokenResponse

from ...models.user import User

from ...services.auth_service import AuthService

from ..dependencies import (
    get_auth_service,
    get_current_user
)


router = APIRouter(

    prefix="/auth",

    tags=["Authentication"]
)


# ==========================================
# CITIZEN REGISTRATION
# ==========================================


@router.post(

    "/register",

    response_model=UserResponse,

    status_code=status.HTTP_201_CREATED
)
def register(

    data: UserCreate,

    service: AuthService = Depends(get_auth_service)

) -> User:

    """Register a new citizen account."""

    return service.register_citizen(data)


# ==========================================
# USER LOGIN
# ==========================================


@router.post(

    "/login",

    response_model=TokenResponse
)
def login(

    form: OAuth2PasswordRequestForm = Depends(),

    service: AuthService = Depends(get_auth_service)

) -> TokenResponse:

    """Authenticate a user and generate an access token."""

    return service.login(

        form.username,

        form.password
    )


# ==========================================
# AUTHENTICATED USER PROFILE
# ==========================================


@router.get(

    "/me",

    response_model=UserResponse
)
def get_profile(

    user: User = Depends(get_current_user)

) -> User:

    """Retrieve the currently authenticated user's profile."""

    return user