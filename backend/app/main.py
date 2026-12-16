from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings

from .core.logging import (
    configure_logging,
    get_logger
)

from .core.exceptions import (
    register_exception_handlers
)
from backend.app.core.security_middleware import (
    SecurityMiddleware,
)

from .api.v1.router import api_router


settings = get_settings()

configure_logging()

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        "%s version %s starting",
        settings.APP_NAME,
        settings.APP_VERSION
    )

    logger.info(
        "Environment: %s",
        settings.ENVIRONMENT
    )

    yield

    logger.info(
        "%s shutting down",
        settings.APP_NAME
    )


def create_app() -> FastAPI:

    application = FastAPI(

        title=settings.APP_NAME,

        description=settings.APP_DESCRIPTION,

        version=settings.APP_VERSION,

        debug=settings.DEBUG,

        lifespan=lifespan,

        docs_url="/docs",

        redoc_url="/redoc"
    )
    application.add_middleware(SecurityMiddleware)
    application.add_middleware(

        CORSMiddleware,

        allow_origins=settings.CORS_ORIGINS,

        allow_credentials=True,

        allow_methods=["*"],

        allow_headers=["*"]
    )

    register_exception_handlers(application)

    application.include_router(
        api_router,
        prefix=settings.API_V1_PREFIX
    )

    @application.get("/", tags=["System"])
    def root():

        return {

            "success": True,

            "message": "Welcome to CivicAI",

            "application": settings.APP_NAME,

            "version": settings.APP_VERSION,

            "description": settings.APP_DESCRIPTION,

            "documentation": "/docs",

            "health": (
                settings.API_V1_PREFIX + "/health"
            )
        }

    return application


app = create_app()