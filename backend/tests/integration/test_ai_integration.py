from unittest.mock import MagicMock

import pytest

from backend.app.api.v1 import assistant

from backend.app.ai.config import AISettings

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
)

from backend.app.knowledge.retrieval import (
    SearchResult,
)

from .conftest import API


@pytest.fixture
def retrieval_only_assistant(monkeypatch):

    chunk = KnowledgeChunk(
        id="integration-test-source",
        source="road_maintenance.md",
        title="Road Maintenance",
        section="Reporting potholes",
        text=(
            "Citizens can submit a road maintenance "
            "complaint using the grievance registration form."
        ),
    )

    retriever = MagicMock()

    retriever.search.return_value = [
        SearchResult(
            chunk=chunk,
            score=0.91,
        ),
    ]

    monkeypatch.setattr(
        assistant,
        "get_retriever",
        lambda: retriever,
    )

    monkeypatch.setattr(
        assistant,
        "get_ai_settings",
        lambda: AISettings(enabled=False),
    )

    def reject_provider_creation(*args, **kwargs):

        pytest.fail(
            "External AI provider must not be created "
            "in retrieval-only mode."
        )

    monkeypatch.setattr(
        assistant,
        "OpenAICompatibleProvider",
        reject_provider_creation,
    )

    return retriever


def test_authenticated_assistant_returns_retrieval_answer(
    client,
    actors,
    retrieval_only_assistant,
):

    response = client.post(
        f"{API}/assistant/ask",

        headers=actors["citizen"].headers,

        json={
            "question": "How do I report a pothole?",
        },
    )

    assert response.status_code == 200, (
        response.text
    )

    result = response.json()

    assert result["mode"] == "retrieval_only"

    assert result["reason"] == "llm_disabled"

    assert result["model_name"] is None

    assert len(result["sources"]) == 1

    assert result["sources"][0]["source"] == (
        "road_maintenance.md"
    )

    assert result["sources"][0]["score"] == 0.91

    assert result["answer"]

    retrieval_only_assistant.search.assert_called_once()


def test_assistant_abstains_without_relevant_sources(
    client,
    actors,
    retrieval_only_assistant,
):

    retrieval_only_assistant.search.return_value = []

    response = client.post(
        f"{API}/assistant/ask",

        headers=actors["citizen"].headers,

        json={
            "question": (
                "Explain quantum field theory."
            ),
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["mode"] == "insufficient_context"

    assert result["reason"] == "no_relevant_context"

    assert result["sources"] == []

    assert result["model_name"] is None


def test_assistant_requires_real_authentication(
    client,
    retrieval_only_assistant,
):

    response = client.post(
        f"{API}/assistant/ask",

        json={
            "question": "How do I register a complaint?",
        },
    )

    assert response.status_code == 401

    retrieval_only_assistant.search.assert_not_called()