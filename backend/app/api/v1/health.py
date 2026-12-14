from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from ...core.config import Settings, get_settings

from ...schemas.health import (
    HealthResponse,
    ApplicationInfoResponse
)


router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check application health"
)
def health_check(
    settings: Settings = Depends(get_settings)
):

    return HealthResponse(

        success=True,

        status="healthy",

        application=settings.APP_NAME,

        version=settings.APP_VERSION,

        environment=settings.ENVIRONMENT,

        timestamp=datetime.now(timezone.utc)
    )


@router.get(
    "/info",
    response_model=ApplicationInfoResponse,
    summary="Get application information"
)
def application_info(
    settings: Settings = Depends(get_settings)
):

    return ApplicationInfoResponse(

        name=settings.APP_NAME,

        version=settings.APP_VERSION,

        description=settings.APP_DESCRIPTION,

        documentation="/docs"
    )