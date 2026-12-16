from fastapi import APIRouter

from .chatbot import router as chatbot_router

from .complaints import router as complaint_router

from .health import router as health_router

from .predictions import router as predictions_router

from .auth import router as auth_router

from .departments import router as department_router

from .admin import router as admin_router

from .officers import router as officer_router

from backend.app.api.attachments import (
    router as attachment_router,
)
from backend.app.api.v1.knowledge import (
    router as knowledge_router,
)
from backend.app.api.v1.assistant import (
    router as assistant_router,
)
from backend.app.api.v1.analytics import (
    router as analytics_router,
)
from backend.app.api.v1.notifications import (
    router as notifications_router,
)
from .operational_health import (
    router as operational_health_router,
)

# ==========================================
# CENTRAL API ROUTER
# ==========================================


api_router = APIRouter()


# System endpoints

api_router.include_router(
    health_router
)


# Authentication endpoints

api_router.include_router(
    auth_router
)


# Department endpoints

api_router.include_router(
    department_router
)


# Administrator endpoints

api_router.include_router(
    admin_router
)


# Officer endpoints

api_router.include_router(
    officer_router
)

api_router.include_router(
    complaint_router
)

api_router.include_router(
    chatbot_router
)

api_router.include_router(
    predictions_router
)

api_router.include_router(
    attachment_router
)
api_router.include_router(
    knowledge_router
)
api_router.include_router(
    assistant_router
)
api_router.include_router(
    analytics_router
)
api_router.include_router(
    notifications_router
)
api_router.include_router(
    operational_health_router
)