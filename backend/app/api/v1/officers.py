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