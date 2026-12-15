import logging

from backend.app.ai.config import (
    AISettings,
)

from backend.app.ai.provider import (
    GenerationProvider,
    ProviderError,
)

from backend.app.ai.prompts import (
    build_messages,
)

from backend.app.ai.response_parser import (
    InvalidGenerationError,
    parse_generated_answer,
)

from backend.app.knowledge.retrieval import (
    KnowledgeRetriever,
    SearchResult,
)

from backend.app.schemas.assistant import (
    AssistantAskResponse,
    AssistantReason,
)

from backend.app.schemas.knowledge import (
    KnowledgeSource,
)


logger = logging.getLogger(__name__)


INSUFFICIENT_CONTEXT_ANSWER = (
    "I could not find enough relevant information "
    "in the CivicAI municipal knowledge base to "
    "answer your question. Please ask about "
    "complaint registration, tracking, municipal "
    "services or photographic evidence."
)


def to_knowledge_source(
    result: SearchResult,
) -> KnowledgeSource:

    return KnowledgeSource(
        chunk_id=result.chunk.id,
        source=result.chunk.source,
        title=result.chunk.title,
        section=result.chunk.section,
        text=result.chunk.text,
        score=round(result.score, 6),
    )


class RAGService:

    def __init__(
        self,
        retriever: KnowledgeRetriever,
        settings: AISettings,
        provider: GenerationProvider | None = None,
    ):
        self._retriever = retriever
        self._settings = settings
        self._provider = provider

    def _insufficient_context(
        self,
        question: str,
        reason: AssistantReason,
    ) -> AssistantAskResponse:

        return AssistantAskResponse(
            question=question,
            answer=INSUFFICIENT_CONTEXT_ANSWER,
            mode="insufficient_context",
            reason=reason,
            model_name=None,
            sources=[],
        )

    def _retrieval_fallback(
        self,
        question: str,
        results: list[SearchResult],
        reason: AssistantReason,
    ) -> AssistantAskResponse:

        passages = [
            (
                f"{result.chunk.title} — "
                f"{result.chunk.section}\n"
                f"{result.chunk.text}"
            )
            for result in results
        ]

        answer = (
            "A generated answer is unavailable. "
            "Here are relevant knowledge-base passages:\n\n"
            + "\n\n".join(passages)
        )

        return AssistantAskResponse(
            question=question,
            answer=answer,
            mode="retrieval_only",
            reason=reason,
            model_name=None,
            sources=[
                to_knowledge_source(result)
                for result in results
            ],
        )

    def ask(
        self,
        question: str,
    ) -> AssistantAskResponse:

        question = question.strip()

        if not 3 <= len(question) <= 1000:
            raise ValueError(
                "Invalid assistant question length."
            )

        results = self._retriever.search(
            query=question,
            top_k=self._settings.retrieval_top_k,
            min_score=self._settings.retrieval_min_score,
        )

        if not results:

            return self._insufficient_context(
                question,
                reason="no_relevant_context",
            )

        if not self._settings.enabled:

            return self._retrieval_fallback(
                question,
                results,
                reason="llm_disabled",
            )

        if self._provider is None:

            return self._retrieval_fallback(
                question,
                results,
                reason="provider_unavailable",
            )

        messages = build_messages(
            question,
            results,
        )

        try:
            raw_response = (
                self._provider.generate(messages)
            )

        except ProviderError:

            logger.warning(
                "AI provider unavailable; "
                "using retrieval fallback."
            )

            return self._retrieval_fallback(
                question,
                results,
                reason="provider_unavailable",
            )

        try:
            generated = parse_generated_answer(
                raw_response,
                allowed_source_ids={
                    result.chunk.id
                    for result in results
                },
            )

        except InvalidGenerationError:

            logger.warning(
                "AI response validation failed; "
                "using retrieval fallback."
            )

            return self._retrieval_fallback(
                question,
                results,
                reason="invalid_generation",
            )

        if (
            generated.status
            == "insufficient_context"
        ):
            return self._insufficient_context(
                question,
                reason="model_abstained",
            )

        results_by_id = {
            result.chunk.id: result
            for result in results
        }

        cited_sources = [
            to_knowledge_source(
                results_by_id[source_id]
            )
            for source_id in generated.source_ids
        ]

        return AssistantAskResponse(
            question=question,
            answer=generated.answer,
            mode="generated",
            reason=None,
            model_name=self._provider.model_name,
            sources=cited_sources,
        )