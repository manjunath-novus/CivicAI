"""Authenticated citizen complaint management REST APIs."""

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Path,
    Query,
    status
)

from ..dependencies import (
    get_complaint_service,
    require_citizen
)

from ...models import User

from ...schemas.complaint import (
    ComplaintCreate,
    ComplaintResponse,
    ComplaintListResponse,
    ComplaintFilter,
    ComplaintHistoryResponse,
    ComplaintStatusUpdate
)

from ...services import ComplaintService


# ==========================================
# CITIZEN COMPLAINT ROUTER
# ==========================================


router = APIRouter(

    prefix="/complaints",

    tags=["Citizen Complaints"]
)


# ==========================================
# REUSABLE API DEPENDENCY TYPES
# ==========================================


CitizenUser = Annotated[

    User,

    Depends(require_citizen)
]


ComplaintServiceDependency = Annotated[

    ComplaintService,

    Depends(get_complaint_service)
]


ComplaintID = Annotated[

    int,

    Path(
        gt=0,
        description="Internal complaint identifier"
    )
]


# ==========================================
# CREATE COMPLAINT
# ==========================================


@router.post(

    "",

    response_model=ComplaintResponse,

    status_code=status.HTTP_201_CREATED,

    summary="Register a municipal complaint"
)
def create_complaint(

    data: ComplaintCreate,

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> ComplaintResponse:

    """Register a complaint for the authenticated citizen."""

    complaint = service.create_complaint(

        data=data,

        actor=current_user
    )

    return ComplaintResponse.model_validate(
        complaint
    )


# ==========================================
# LIST CITIZEN COMPLAINTS
# ==========================================


@router.get(

    "",

    response_model=ComplaintListResponse,

    summary="List my complaints"
)
def list_complaints(

    filters: Annotated[ComplaintFilter, Query()],

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> ComplaintListResponse:

    """Return filtered complaints owned by the citizen."""

    return service.list_complaints(

        filters=filters,

        actor=current_user
    )


# ==========================================
# TRACK COMPLAINT BY REFERENCE
# ==========================================


@router.get(

    "/reference/{reference_id}",

    response_model=ComplaintResponse,

    summary="Track complaint using reference number"
)
def get_complaint_by_reference(

    reference_id: Annotated[

        str,

        Path(
            min_length=1,
            max_length=64,
            description="Public complaint tracking reference"
        )
    ],

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> ComplaintResponse:

    """Retrieve a citizen-owned complaint by reference."""

    complaint = service.get_by_reference(

        reference_id=reference_id,

        actor=current_user
    )

    return ComplaintResponse.model_validate(
        complaint
    )


# ==========================================
# RETRIEVE COMPLAINT BY ID
# ==========================================


@router.get(

    "/{complaint_id}",

    response_model=ComplaintResponse,

    summary="Retrieve complaint details"
)
def get_complaint(

    complaint_id: ComplaintID,

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> ComplaintResponse:

    """Retrieve a complaint owned by the authenticated citizen."""

    complaint = service.get_complaint(

        complaint_id=complaint_id,

        actor=current_user
    )

    return ComplaintResponse.model_validate(
        complaint
    )


# ==========================================
# RETRIEVE COMPLAINT HISTORY
# ==========================================


@router.get(

    "/{complaint_id}/history",

    response_model=list[ComplaintHistoryResponse],

    summary="Retrieve complaint status history"
)
def get_complaint_history(

    complaint_id: ComplaintID,

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> list[ComplaintHistoryResponse]:

    """Return chronological history of a citizen-owned complaint."""

    history = service.get_complaint_history(

        complaint_id=complaint_id,

        actor=current_user
    )

    return [

        ComplaintHistoryResponse.model_validate(event)

        for event in history
    ]


# ==========================================
# UPDATE COMPLAINT STATUS
# ==========================================


@router.patch(

    "/{complaint_id}/status",

    response_model=ComplaintResponse,

    summary="Close or reopen a resolved complaint"
)
def update_complaint_status(

    complaint_id: ComplaintID,

    data: ComplaintStatusUpdate,

    current_user: CitizenUser,

    service: ComplaintServiceDependency

) -> ComplaintResponse:

    """Allow citizens to close or reopen their resolved complaints."""

    complaint = service.update_status(

        complaint_id=complaint_id,

        data=data,

        actor=current_user
    )

    return ComplaintResponse.model_validate(
        complaint
    )