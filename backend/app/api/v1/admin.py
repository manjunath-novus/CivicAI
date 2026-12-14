from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session

from ...database.session import get_db

from ...models.user import User

from ...models.department import Department

from ...schemas.user import (
    UserResponse,
    OfficerCreate
)

from ...schemas.department import (
    DepartmentCreate,
    DepartmentResponse
)

from ...repositories.user_repository import (
    UserRepository
)

from ...services.auth_service import AuthService

from ...services.department_service import (
    DepartmentService
)

from ..dependencies import (
    require_admin,
    get_auth_service,
    get_department_service
)


router = APIRouter(

    prefix="/admin",

    tags=["Administration"],

    dependencies=[
        Depends(require_admin)
    ]
)


# ==========================================
# ADMINISTRATOR DASHBOARD
# ==========================================


@router.get("/dashboard")
def admin_dashboard(

    admin: User = Depends(require_admin)

):

    """Retrieve administrator dashboard information."""

    return {

        "message": "Welcome to the admin dashboard",

        "administrator": admin.name,

        "role": admin.role
    }


# ==========================================
# LIST REGISTERED USERS
# ==========================================


@router.get(

    "/users",

    response_model=list[UserResponse]
)
def list_users(

    skip: int = Query(
        default=0,
        ge=0
    ),

    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),

    db: Session = Depends(get_db)

) -> list[User]:

    """Retrieve registered users with pagination."""

    repository = UserRepository(db)

    return repository.get_all(

        skip,

        limit
    )


# ==========================================
# CREATE MUNICIPAL DEPARTMENT
# ==========================================


@router.post(

    "/departments",

    response_model=DepartmentResponse,

    status_code=status.HTTP_201_CREATED
)
def create_department(

    data: DepartmentCreate,

    service: DepartmentService = Depends(
        get_department_service
    )

) -> Department:

    """Create a new municipal department."""

    return service.create_department(data)


# ==========================================
# CREATE MUNICIPAL OFFICER
# ==========================================


@router.post(

    "/officers",

    response_model=UserResponse,

    status_code=status.HTTP_201_CREATED
)
def create_officer(

    data: OfficerCreate,

    service: AuthService = Depends(
        get_auth_service
    )

) -> User:

    """Create an officer assigned to an active department."""

    return service.create_officer(data)