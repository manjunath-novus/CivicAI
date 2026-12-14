import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from starlette.exceptions import (
    HTTPException as StarletteHTTPException
)


logger = logging.getLogger(__name__)


class CivicAIException(Exception):

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "APPLICATION_ERROR"
    ):

        self.message = message
        self.status_code = status_code
        self.error_code = error_code

        super().__init__(message)


class ResourceNotFoundException(CivicAIException):

    def __init__(self, message="Resource not found"):

        super().__init__(
            message=message,
            status_code=404,
            error_code="RESOURCE_NOT_FOUND"
        )


class UnauthorizedException(CivicAIException):

    def __init__(self, message="Unauthorized access"):

        super().__init__(
            message=message,
            status_code=401,
            error_code="UNAUTHORIZED"
        )


class ForbiddenException(CivicAIException):

    def __init__(self, message="Access forbidden"):

        super().__init__(
            message=message,
            status_code=403,
            error_code="FORBIDDEN"
        )


class ConflictException(CivicAIException):

    def __init__(self, message="Resource already exists"):

        super().__init__(
            message=message,
            status_code=409,
            error_code="CONFLICT"
        )


def register_exception_handlers(app: FastAPI):

    @app.exception_handler(CivicAIException)
    async def civicai_exception_handler(
        request: Request,
        exc: CivicAIException
    ):

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.error_code,
                    "message": exc.message
                }
            }
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException
    ):

        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            content={
                "success": False,
                "error": {
                    "code": f"HTTP_{exc.status_code}",
                    "message": exc.detail
                }
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
    ):

        errors = [
            {
                "location": list(error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            }
            for error in exc.errors()
        ]

        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request data",
                    "details": errors
                }
            }
        )

    @app.exception_handler(Exception)
    async def internal_exception_handler(
        request: Request,
        exc: Exception
    ):

        logger.error(
            "Unhandled application error",
            exc_info=exc
        )

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred"
                }
            }
        )