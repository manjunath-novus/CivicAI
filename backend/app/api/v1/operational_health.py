"""Operational liveness and readiness probes."""

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.database.session import get_db


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/health",
    tags=["Operational Health"],
)


@router.get("/live")
def liveness():

    return {
        "status": "alive",
    }


@router.get(
    "/ready",
    responses={
        503: {
            "description": (
                "Database is unavailable."
            ),
        },
    },
)
def readiness(
    db: Session = Depends(get_db),
):

    try:

        db.execute(
            text("SELECT 1")
        ).scalar_one()

    except SQLAlchemyError as exc:

        logger.warning(
            "readiness_check_failed error_type=%s",
            type(exc).__name__,
        )

        return JSONResponse(
            status_code=503,

            content={
                "status": "not_ready",
                "checks": {
                    "database": "unavailable",
                },
            },
        )

    return {
        "status": "ready",
        "checks": {
            "database": "available",
        },
    }