import logging

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from backend.app.api.dependencies import (
    get_current_user,
)

from backend.app.models.user import User

from backend.app.ai.config import (
    get_ai_settings,
)

from backend.app.ai.provider import (
    OpenAICompatibleProvider,
)

from backend.app.knowledge.retrieval import (
    get_retriever,
)

from backend.app.schemas.assistant import (
    AssistantAskRequest,
    AssistantAskResponse,
)

from backend.app.services.rag_service import (
    RAGService,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/assistant",
    tags=["Municipal AI Assistant"],
)


def provide_rag_service() -> RAGService:

    try:
        settings = get_ai_settings()

        retriever = get_retriever()

        provider = (
            OpenAICompatibleProvider(settings)
            if settings.enabled
            else None
        )

        return RAGService(
            retriever=retriever,
            settings=settings,
            provider=provider,
        )

    except Exception:

        logger.error(
            "Municipal AI assistant initialization failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Municipal knowledge assistant "
                "is temporarily unavailable."
            ),
        )


@router.post(
    "/ask",
    response_model=AssistantAskResponse,
)
def ask_assistant(
    payload: AssistantAskRequest,

    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],

) -> AssistantAskResponse:

    if not current_user.is_active:

        raise HTTPException(
            status_code=403,
            detail="Inactive account.",
        )

    service = provide_rag_service()

    try:
        return service.ask(
            payload.question
        )

    except Exception:

        logger.error(
            "Municipal assistant request failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to answer your question "
                "at this time."
            ),
        )