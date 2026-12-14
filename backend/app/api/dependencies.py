from fastapi import Depends, HTTPException, status

from ..services.chatbot_service import ChatbotService

from fastapi.security import OAuth2PasswordBearer

from jwt.exceptions import InvalidTokenError

from sqlalchemy.orm import Session

from ..repositories import ComplaintRepository

from ..services import (
    ComplaintService,
    AssignmentService
)

from ..core.config import get_settings

from ..core.security import decode_access_token

from ..core.exceptions import ForbiddenException

from ..database.session import get_db

from ..models.user import User, UserRole

from ..repositories.user_repository import (
    UserRepository
)

from ..repositories.department_repository import (
    DepartmentRepository
)

from ..services.auth_service import AuthService

from ..services.department_service import (
    DepartmentService
)


settings = get_settings()


# ==========================================
# OAUTH2 AUTHENTICATION SCHEME
# ==========================================


oauth2_scheme = OAuth2PasswordBearer(

    tokenUrl=(
        settings.API_V1_PREFIX + "/auth/login"
    )
)


# ==========================================
# AUTHENTICATION SERVICE DEPENDENCY
# ==========================================


def get_auth_service(
    db: Session = Depends(get_db)
) -> AuthService:

    """Provide an authentication service instance."""

    return AuthService(

        UserRepository(db),

        DepartmentRepository(db)
    )


# ==========================================
# DEPARTMENT SERVICE DEPENDENCY
# ==========================================


def get_department_service(
    db: Session = Depends(get_db)
) -> DepartmentService:

    """Provide a department service instance."""

    return DepartmentService(

        DepartmentRepository(db)
    )


# ==========================================
# CURRENT AUTHENTICATED USER
# ==========================================


def get_current_user(

    token: str = Depends(oauth2_scheme),

    db: Session = Depends(get_db)

) -> User:

    """Validate the access token and retrieve its user."""

    credentials_error = HTTPException(

        status_code=status.HTTP_401_UNAUTHORIZED,

        detail="Invalid or expired access token.",

        headers={
            "WWW-Authenticate": "Bearer"
        }
    )

    # Validate JWT and extract user ID.

    try:

        user_id = decode_access_token(token)

    except InvalidTokenError:

        raise credentials_error

    # Retrieve the user from the database.

    repository = UserRepository(db)

    user = repository.get_by_id(user_id)

    # Reject nonexistent or inactive users.

    if user is None or not user.is_active:

        raise credentials_error

    return user


# ==========================================
# ROLE-BASED ACCESS CONTROL
# ==========================================


def require_roles(*allowed_roles: UserRole):

    """Create a dependency that enforces allowed roles."""

    allowed_values = {

        role.value for role in allowed_roles
    }

    def role_checker(

        user: User = Depends(get_current_user)

    ) -> User:

        if user.role not in allowed_values:

            raise ForbiddenException(

                "You do not have permission "
                "to access this resource."
            )

        return user

    return role_checker


# ==========================================
# PREDEFINED ROLE DEPENDENCIES
# ==========================================


require_admin = require_roles(
    UserRole.ADMIN
)


require_officer = require_roles(
    UserRole.OFFICER
)


require_citizen = require_roles(
    UserRole.CITIZEN
)


# Allow either administrators or officers.

require_admin_or_officer = require_roles(

    UserRole.ADMIN,

    UserRole.OFFICER
)

# ==========================================
# COMPLAINT SERVICE DEPENDENCY
# ==========================================


def get_complaint_service(
    db: Session = Depends(get_db)
) -> ComplaintService:

    """Construct a complaint service using a shared database session."""

    complaint_repository = ComplaintRepository(db)

    user_repository = UserRepository(db)

    department_repository = DepartmentRepository(db)

    assignment_service = AssignmentService(
        department_repository
    )

    return ComplaintService(

        complaints=complaint_repository,

        users=user_repository,

        assignment=assignment_service
    )

def get_chatbot_service(
    db: Session = Depends(get_db)
) -> ChatbotService:

    return ChatbotService(db)