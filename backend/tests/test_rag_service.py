import json

from unittest.mock import MagicMock

import pytest

from backend.app.ai.config import AISettings

from backend.app.ai.provider import (
    ProviderError,
)

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
)

from backend.app.knowledge.retrieval import (
    SearchResult,
)

from backend.app.services.rag_service import (
    RAGService,
)


QUESTION = "How do I report a pothole?"


@pytest.fixture
def retriever():

    retriever = MagicMock()

    retriever.search.return_value = [
        SearchResult(
            chunk=KnowledgeChunk(
                id="road-chunk",
                source="roads.md",
                title="Road Maintenance",
                section="Reporting",
                text="Report potholes and damaged roads.",
            ),
            score=0.85,
        )
    ]

    return retriever


@pytest.fixture
def provider():

    provider = MagicMock()

    provider.model_name = "test-model"

    provider.generate.return_value = json.dumps({
        "status": "answered",
        "answer": "Report potholes through CivicAI.",
        "source_ids": ["road-chunk"],
    })

    return provider


@pytest.fixture
def enabled_settings():

    return AISettings(
        enabled=True,
        api_key="test-key",
        model="test-model",
    )


def test_generates_grounded_answer(
    retriever,
    provider,
    enabled_settings,
):

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "generated"

    assert response.model_name == "test-model"

    assert response.reason is None

    assert response.sources[0].chunk_id == (
        "road-chunk"
    )

    assert response.sources[0].source == "roads.md"

    provider.generate.assert_called_once()


def test_uses_configured_retrieval_settings(
    retriever,
):

    settings = AISettings(
        retrieval_top_k=4,
        retrieval_min_score=0.5,
    )

    service = RAGService(
        retriever,
        settings,
    )

    service.ask(QUESTION)

    retriever.search.assert_called_once_with(
        query=QUESTION,
        top_k=4,
        min_score=0.5,
    )


def test_skips_generation_without_context(
    retriever,
    provider,
    enabled_settings,
):

    retriever.search.return_value = []

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(
        "Explain quantum mechanics."
    )

    assert response.mode == "insufficient_context"

    assert response.reason == "no_relevant_context"

    assert response.sources == []

    provider.generate.assert_not_called()


def test_retrieval_fallback_when_ai_disabled(
    retriever,
    provider,
):

    service = RAGService(
        retriever,
        AISettings(),
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "retrieval_only"

    assert response.reason == "llm_disabled"

    assert response.model_name is None

    assert "Report potholes" in response.answer

    provider.generate.assert_not_called()


def test_fallback_when_provider_missing(
    retriever,
    enabled_settings,
):

    service = RAGService(
        retriever,
        enabled_settings,
        provider=None,
    )

    response = service.ask(QUESTION)

    assert response.mode == "retrieval_only"

    assert response.reason == "provider_unavailable"


def test_fallback_after_provider_failure(
    retriever,
    provider,
    enabled_settings,
):

    provider.generate.side_effect = (
        ProviderError("Test failure")
    )

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "retrieval_only"

    assert response.reason == "provider_unavailable"

    assert len(response.sources) == 1


def test_fallback_after_invalid_generation(
    retriever,
    provider,
    enabled_settings,
):

    provider.generate.return_value = (
        "Invalid generated output."
    )

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "retrieval_only"

    assert response.reason == "invalid_generation"


def test_rejects_fabricated_citation(
    retriever,
    provider,
    enabled_settings,
):

    provider.generate.return_value = json.dumps({
        "status": "answered",
        "answer": "Unsupported answer.",
        "source_ids": ["fake-source"],
    })

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "retrieval_only"

    assert response.reason == "invalid_generation"

    assert "Unsupported answer." not in response.answer

    assert response.sources[0].chunk_id == "road-chunk"


def test_respects_model_abstention(
    retriever,
    provider,
    enabled_settings,
):

    provider.generate.return_value = json.dumps({
        "status": "insufficient_context",
        "answer": "Not enough information.",
        "source_ids": [],
    })

    service = RAGService(
        retriever,
        enabled_settings,
        provider,
    )

    response = service.ask(QUESTION)

    assert response.mode == "insufficient_context"

    assert response.reason == "model_abstained"

    assert response.sources == []


def test_rejects_invalid_question(retriever):

    service = RAGService(
        retriever,
        AISettings(),
    )

    with pytest.raises(ValueError):

        service.ask(" ")

    retriever.search.assert_not_called()