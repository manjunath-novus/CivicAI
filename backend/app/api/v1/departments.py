from fastapi import APIRouter, Depends

from ...schemas.department import DepartmentResponse

from ...services.department_service import (
    DepartmentService
)

from ...models.user import User

from ..dependencies import (
    get_current_user,
    get_department_service
)


router = APIRouter(

    prefix="/departments",

    tags=["Departments"]
)


# ==========================================
# LIST ACTIVE MUNICIPAL DEPARTMENTS
# ==========================================


@router.get(

    "",

    response_model=list[DepartmentResponse]
)
def list_departments(

    user: User = Depends(get_current_user),

    service: DepartmentService = Depends(
        get_department_service
    )

) -> list[DepartmentResponse]:

    """Retrieve active municipal departments."""

    return service.get_departments()