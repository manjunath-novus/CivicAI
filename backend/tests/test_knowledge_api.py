from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.app.api.v1 import knowledge

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
)

from backend.app.knowledge.retrieval import (
    SearchResult,
)


@pytest.fixture
def knowledge_context():

    actor = SimpleNamespace(
        id=2,
        role="citizen",
        is_active=True,
    )

    retriever = MagicMock()

    retriever.model_name = (
        "test-embedding-model"
    )

    retriever.search.return_value = [
        SearchResult(
            chunk=KnowledgeChunk(
                id="road-chunk",
                source="roads.md",
                title="Road Maintenance",
                section="Reporting",
                text="Report potholes.",
            ),
            score=0.85,
        )
    ]

    app = FastAPI()

    app.include_router(
        knowledge.router,
        prefix="/api/v1",
    )

    app.dependency_overrides[
        knowledge.get_current_user
    ] = lambda: actor

    app.dependency_overrides[
        knowledge.provide_retriever
    ] = lambda: retriever

    with TestClient(app) as client:

        yield SimpleNamespace(
            client=client,
            actor=actor,
            retriever=retriever,
            app=app,
        )


def test_search_returns_source_metadata(
    knowledge_context,
):

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Report a pothole",
            "top_k": 3,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["sufficient_context"] is True

    assert data["results"][0]["source"] == (
        "roads.md"
    )

    assert data["results"][0]["score"] == (
        0.85
    )


def test_search_handles_no_relevant_context(
    knowledge_context,
):

    knowledge_context.retriever.search.return_value = []

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Explain quantum mechanics",
        },
    )

    assert response.status_code == 200

    assert (
        response.json()["sufficient_context"]
        is False
    )

    assert response.json()["results"] == []


def test_rejects_invalid_query(
    knowledge_context,
):

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": " ",
        },
    )

    assert response.status_code == 422


def test_rejects_invalid_top_k(
    knowledge_context,
):

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Report potholes",
            "top_k": 100,
        },
    )

    assert response.status_code == 422


def test_denies_unauthenticated_search(
    knowledge_context,
):

    def reject_authentication():

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    knowledge_context.app.dependency_overrides[
        knowledge.get_current_user
    ] = reject_authentication

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Report potholes",
        },
    )

    assert response.status_code == 401

    knowledge_context.retriever.search.assert_not_called()


def test_handles_retrieval_failure(
    knowledge_context,
):

    knowledge_context.retriever.search.side_effect = (
        RuntimeError("Test retrieval failure")
    )

    response = knowledge_context.client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Report potholes",
        },
    )

    assert response.status_code == 503