from fastapi import HTTPException, status

from ..interfaces.repository_interface import (
    IUserRepository,
    IDepartmentRepository
)

from ..models.user import User, UserRole

from ..schemas.user import (
    UserCreate,
    OfficerCreate
)

from ..schemas.auth import TokenResponse

from ..core.config import get_settings

from ..core.security import (
    hash_password,
    verify_password,
    create_access_token,
    DUMMY_PASSWORD_HASH
)

from ..core.exceptions import (
    ConflictException,
    ResourceNotFoundException
)


class AuthService:

    """Business logic for user authentication and registration."""

    def __init__(
        self,
        users: IUserRepository,
        departments: IDepartmentRepository
    ):

        self.users = users

        self.departments = departments

    # ==========================================
    # INTERNAL USER CREATION
    # ==========================================

    def _create_user(
        self,
        data: UserCreate,
        role: UserRole,
        department_id: int | None = None
    ) -> User:

        # Prevent duplicate email addresses.

        if self.users.get_by_email(data.email):

            raise ConflictException(
                "Email is already registered."
            )

        # Prevent duplicate mobile numbers.

        if self.users.get_by_phone(data.phone):

            raise ConflictException(
                "Phone number is already registered."
            )

        # Create the user with a securely hashed password.

        user = User(

            name=data.name,

            email=data.email.lower(),

            phone=data.phone,

            password_hash=hash_password(
                data.password
            ),

            role=role.value,

            is_active=True,

            department_id=department_id
        )

        return self.users.create(user)

    # ==========================================
    # CITIZEN REGISTRATION
    # ==========================================

    def register_citizen(
        self,
        data: UserCreate
    ) -> User:

        """Register a new citizen account."""

        return self._create_user(

            data,

            UserRole.CITIZEN
        )

    # ==========================================
    # ADMINISTRATOR CREATION
    # ==========================================

    def create_admin(
        self,
        data: UserCreate
    ) -> User:

        """Create an administrator through trusted functionality."""

        return self._create_user(

            data,

            UserRole.ADMIN
        )

    # ==========================================
    # OFFICER CREATION
    # ==========================================

    def create_officer(
        self,
        data: OfficerCreate
    ) -> User:

        """Create an officer assigned to an active department."""

        department = self.departments.get_by_id(
            data.department_id
        )

        if department is None or not department.is_active:

            raise ResourceNotFoundException(
                "Active department not found."
            )

        return self._create_user(

            data,

            UserRole.OFFICER,

            department_id=data.department_id
        )

    # ==========================================
    # USER AUTHENTICATION
    # ==========================================

    def authenticate(
        self,
        email: str,
        password: str
    ) -> User:

        """Authenticate a user using email and password."""

        user = self.users.get_by_email(email)

        # Reject excessively long passwords before hashing.

        if len(password) > 128:

            raise HTTPException(

                status_code=status.HTTP_401_UNAUTHORIZED,

                detail="Invalid email or password.",

                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        # Use a dummy hash when the account does not exist.

        stored_hash = (

            user.password_hash

            if user is not None

            else DUMMY_PASSWORD_HASH
        )

        valid_password = verify_password(

            password,

            stored_hash
        )

        # Reject invalid credentials and inactive accounts.

        if (

            user is None

            or not valid_password

            or not user.is_active
        ):

            raise HTTPException(

                status_code=status.HTTP_401_UNAUTHORIZED,

                detail="Invalid email or password.",

                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        return user

    # ==========================================
    # USER LOGIN AND JWT GENERATION
    # ==========================================

    def login(
        self,
        email: str,
        password: str
    ) -> TokenResponse:

        """Authenticate a user and generate an access token."""

        user = self.authenticate(

            email,

            password
        )

        settings = get_settings()

        access_token = create_access_token(
            user.id
        )

        return TokenResponse(

            access_token=access_token,

            token_type="bearer",

            expires_in=(
                settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            )
        )