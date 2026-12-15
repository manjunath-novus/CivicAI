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

from backend.app.knowledge.retrieval import (
    KnowledgeRetriever,
    get_retriever,
)

from backend.app.schemas.knowledge import (
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSource,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge Base"],
)


def provide_retriever() -> KnowledgeRetriever:

    try:
        return get_retriever()

    except Exception as exc:

        logger.exception(
            "Knowledge index unavailable."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Municipal knowledge service "
                "is temporarily unavailable."
            ),
        ) from exc


@router.post(
    "/search",
    response_model=KnowledgeSearchResponse,
)
def search_knowledge(
    payload: KnowledgeSearchRequest,
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    retriever: Annotated[
        KnowledgeRetriever,
        Depends(provide_retriever),
    ],
) -> KnowledgeSearchResponse:

    if not current_user.is_active:

        raise HTTPException(
            status_code=403,
            detail="Inactive account.",
        )

    try:
        results = retriever.search(
            query=payload.query,
            top_k=payload.top_k,
        )

    except Exception as exc:

        logger.exception(
            "Knowledge retrieval failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to search municipal "
                "knowledge at this time."
            ),
        ) from exc

    sources = [
        KnowledgeSource(
            chunk_id=result.chunk.id,
            source=result.chunk.source,
            title=result.chunk.title,
            section=result.chunk.section,
            text=result.chunk.text,
            score=round(
                result.score,
                6,
            ),
        )
        for result in results
    ]

    return KnowledgeSearchResponse(
        query=payload.query,
        model_name=retriever.model_name,
        results=sources,
        sufficient_context=bool(sources),
        message=(
            "Relevant knowledge sources found."
            if sources
            else (
                "No sufficiently relevant "
                "knowledge sources found."
            )
        ),
    )