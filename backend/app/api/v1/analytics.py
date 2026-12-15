from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from pydantic import ValidationError

from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_current_user,
)

from backend.app.database.session import get_db

from backend.app.models.user import User

from backend.app.repositories.analytics_repository import (
    AnalyticsRepository,
    enum_value,
)

from backend.app.schemas.analytics import (
    AnalyticsDateRange,
    AnalyticsOverviewResponse,
    ComplaintTrendResponse,
    DepartmentAnalyticsResponse,
    TrendGranularity,
    default_date_range,
)

from backend.app.services.analytics_service import (
    AnalyticsService,
)


router = APIRouter(
    prefix="/admin/analytics",
    tags=["Admin Analytics"],
)


def require_analytics_admin(
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
) -> User:

    if (
        not current_user.is_active
        or enum_value(current_user.role) != "admin"
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Administrator access required."
            ),
        )

    return current_user


def resolve_date_range(
    start_date: Annotated[
        date | None,
        Query(),
    ] = None,

    end_date: Annotated[
        date | None,
        Query(),
    ] = None,

) -> AnalyticsDateRange:

    if (
        start_date is None
        and end_date is None
    ):
        return default_date_range()

    if (
        start_date is None
        or end_date is None
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "Both start_date and end_date "
                "must be provided."
            ),
        )

    try:
        return AnalyticsDateRange(
            start_date=start_date,
            end_date=end_date,
        )

    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "Invalid date range. Start date must "
                "not follow end date, and the range "
                "must not exceed 366 days."
            ),
        ) from exc


def provide_analytics_service(
    db: Annotated[
        Session,
        Depends(get_db),
    ],
) -> AnalyticsService:

    return AnalyticsService(
        AnalyticsRepository(db)
    )


DateRange = Annotated[
    AnalyticsDateRange,
    Depends(resolve_date_range),
]

AdminUser = Annotated[
    User,
    Depends(require_analytics_admin),
]

Service = Annotated[
    AnalyticsService,
    Depends(provide_analytics_service),
]


@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
)
def get_analytics_overview(
    admin: AdminUser,
    date_range: DateRange,
    service: Service,
):

    return service.get_overview(
        date_range
    )


@router.get(
    "/departments",
    response_model=DepartmentAnalyticsResponse,
)
def get_department_analytics(
    admin: AdminUser,
    date_range: DateRange,
    service: Service,
):

    return service.get_department_analytics(
        date_range
    )


@router.get(
    "/trends",
    response_model=ComplaintTrendResponse,
)
def get_complaint_trends(
    admin: AdminUser,
    date_range: DateRange,
    service: Service,

    granularity: Annotated[
        TrendGranularity,
        Query(),
    ] = "daily",
):

    return service.get_trends(
        date_range,
        granularity,
    )