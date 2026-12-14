from typing import Annotated

from fastapi import Depends, Path, Query

from ...models import User

from ...schemas.complaint import (
    ComplaintResponse,
    ComplaintFilter,
    ComplaintListResponse,
    ComplaintHistoryResponse,
    ComplaintStatusUpdate
)

from ...services.complaint_service import ComplaintService

from ..dependencies import (
    require_officer,
    get_complaint_service
)

from fastapi import APIRouter, Depends

from ...models.user import User

from ..dependencies import require_officer


router = APIRouter(

    prefix="/officers",

    tags=["Officers"],

    dependencies=[
        Depends(require_officer)
    ]
)


# ==========================================
# OFFICER DASHBOARD
# ==========================================


@router.get("/dashboard")
def officer_dashboard(

    officer: User = Depends(require_officer)

):

    """Retrieve authenticated officer dashboard information."""

    return {

        "message": "Welcome to the officer dashboard",

        "officer": officer.name,

        "role": officer.role,

        "department_id": officer.department_id
    }

# ==========================================
# OFFICER COMPLAINT DEPENDENCY TYPES
# ==========================================


OfficerUser = Annotated[
    User,
    Depends(require_officer)
]


OfficerComplaintService = Annotated[
    ComplaintService,
    Depends(get_complaint_service)
]


OfficerComplaintID = Annotated[
    int,
    Path(
        gt=0,
        description="Internal complaint identifier"
    )
]


OfficerComplaintQuery = Annotated[
    ComplaintFilter,
    Query()
]


# ==========================================
# LIST ASSIGNED COMPLAINTS
# ==========================================


@router.get(
    "/complaints",
    response_model=ComplaintListResponse,
    summary="List my assigned complaints"
)
def list_officer_complaints(
    filters: OfficerComplaintQuery,
    current_user: OfficerUser,
    service: OfficerComplaintService
):

    """
    Retrieve complaints assigned to the authenticated
    municipal officer.

    Supports searching, filtering and pagination.
    """

    return service.list_complaints(
        filters=filters,
        actor=current_user
    )


# ==========================================
# GET ASSIGNED COMPLAINT DETAILS
# ==========================================


@router.get(
    "/complaints/{complaint_id}",
    response_model=ComplaintResponse,
    summary="Get assigned complaint details"
)
def get_officer_complaint(
    complaint_id: OfficerComplaintID,
    current_user: OfficerUser,
    service: OfficerComplaintService
):

    """
    Retrieve complaint details when the complaint
    is assigned to the authenticated officer.
    """

    return service.get_complaint(
        complaint_id=complaint_id,
        actor=current_user
    )


# ==========================================
# GET COMPLAINT STATUS HISTORY
# ==========================================


@router.get(
    "/complaints/{complaint_id}/history",
    response_model=list[ComplaintHistoryResponse],
    summary="Review assigned complaint history"
)
def get_officer_complaint_history(
    complaint_id: OfficerComplaintID,
    current_user: OfficerUser,
    service: OfficerComplaintService
):

    """
    Retrieve the chronological lifecycle history
    of an assigned complaint.
    """

    return service.get_complaint_history(
        complaint_id=complaint_id,
        actor=current_user
    )


# ==========================================
# UPDATE COMPLAINT STATUS
# ==========================================


@router.patch(
    "/complaints/{complaint_id}/status",
    response_model=ComplaintResponse,
    summary="Update assigned complaint status"
)
def update_officer_complaint_status(
    complaint_id: OfficerComplaintID,
    data: ComplaintStatusUpdate,
    current_user: OfficerUser,
    service: OfficerComplaintService
):

    """
    Update the lifecycle status of an assigned complaint.

    Permitted officer transitions:

    - assigned -> in_progress
    - in_progress -> resolved

    Officers cannot assign, reject, close or reopen
    complaints.
    """

    return service.update_status(
        complaint_id=complaint_id,
        data=data,
        actor=current_user
    )