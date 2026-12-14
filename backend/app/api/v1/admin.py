from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)
from typing import Annotated

from fastapi import Path, Query

from ...schemas.complaint import (
    ComplaintResponse,
    ComplaintFilter,
    ComplaintListResponse,
    ComplaintAssign,
    ComplaintPriorityUpdate,
    ComplaintStatusUpdate,
    ComplaintHistoryResponse
)

from ...services.complaint_service import ComplaintService

from ..dependencies import get_complaint_service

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

# ==========================================
# COMPLAINT MANAGEMENT DEPENDENCY TYPES
# ==========================================


AdminUser = Annotated[
    User,
    Depends(require_admin)
]


AdminComplaintService = Annotated[
    ComplaintService,
    Depends(get_complaint_service)
]


AdminComplaintID = Annotated[
    int,
    Path(
        gt=0,
        description="Internal complaint identifier"
    )
]


AdminComplaintQuery = Annotated[
    ComplaintFilter,
    Query()
]


# ==========================================
# LIST ALL MUNICIPAL COMPLAINTS
# ==========================================


@router.get(
    "/complaints",
    response_model=ComplaintListResponse,
    summary="List all municipal complaints"
)
def list_admin_complaints(
    filters: AdminComplaintQuery,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """
    Retrieve all municipal complaints.

    Supports category, status, priority, department,
    officer, search and pagination filters.
    """

    return service.list_complaints(
        filters=filters,
        actor=current_user
    )


# ==========================================
# GET COMPLAINT DETAILS
# ==========================================


@router.get(
    "/complaints/{complaint_id}",
    response_model=ComplaintResponse,
    summary="Get municipal complaint details"
)
def get_admin_complaint(
    complaint_id: AdminComplaintID,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """Retrieve complete details of a municipal complaint."""

    return service.get_complaint(
        complaint_id=complaint_id,
        actor=current_user
    )


# ==========================================
# GET COMPLAINT HISTORY
# ==========================================


@router.get(
    "/complaints/{complaint_id}/history",
    response_model=list[ComplaintHistoryResponse],
    summary="Review complaint status history"
)
def get_admin_complaint_history(
    complaint_id: AdminComplaintID,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """Retrieve the chronological complaint status history."""

    return service.get_complaint_history(
        complaint_id=complaint_id,
        actor=current_user
    )


# ==========================================
# ASSIGN MUNICIPAL OFFICER
# ==========================================


@router.patch(
    "/complaints/{complaint_id}/assign",
    response_model=ComplaintResponse,
    summary="Assign a municipal officer"
)
def assign_complaint_officer(
    complaint_id: AdminComplaintID,
    data: ComplaintAssign,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """
    Assign an eligible municipal officer to a pending complaint.

    The officer must be active and belong to
    the complaint's responsible department.
    """

    return service.assign_officer(
        complaint_id=complaint_id,
        data=data,
        actor=current_user
    )


# ==========================================
# UPDATE COMPLAINT PRIORITY
# ==========================================


@router.patch(
    "/complaints/{complaint_id}/priority",
    response_model=ComplaintResponse,
    summary="Update complaint priority"
)
def update_admin_complaint_priority(
    complaint_id: AdminComplaintID,
    data: ComplaintPriorityUpdate,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """
    Modify the priority of a non-terminal complaint.

    Supported priorities: low, medium, high and critical.
    """

    return service.update_priority(
        complaint_id=complaint_id,
        data=data,
        actor=current_user
    )


# ==========================================
# ADMINISTRATIVE STATUS UPDATE
# ==========================================


@router.patch(
    "/complaints/{complaint_id}/status",
    response_model=ComplaintResponse,
    summary="Perform administrative complaint status update"
)
def update_admin_complaint_status(
    complaint_id: AdminComplaintID,
    data: ComplaintStatusUpdate,
    current_user: AdminUser,
    service: AdminComplaintService
):

    """
    Perform an authorized administrative lifecycle transition.

    Administrators can start investigations, resolve,
    reject or reopen complaints when the current
    lifecycle state permits the operation.

    Officer assignment requires the dedicated assign endpoint.
    Complaint closure is restricted to the citizen owner.
    """

    return service.update_status(
        complaint_id=complaint_id,
        data=data,
        actor=current_user
    )