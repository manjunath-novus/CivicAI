import numpy as np
import pytest

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
)

from backend.app.knowledge.index import (
    build_index,
    load_index,
    save_index,
    normalize_vectors,
)

from backend.app.knowledge.retrieval import (
    KnowledgeRetriever,
)


class FakeEmbedder:

    model_name = "test-embedding-model"

    def encode(self, texts):

        vectors = []

        for text in texts:

            text = text.lower()

            if "road" in text or "pothole" in text:

                vectors.append(
                    [1.0, 0.0, 0.0]
                )

            elif "water" in text:

                vectors.append(
                    [0.0, 1.0, 0.0]
                )

            else:

                vectors.append(
                    [0.0, 0.0, 1.0]
                )

        return np.array(
            vectors,
            dtype=np.float32,
        )


@pytest.fixture
def chunks():

    return [
        KnowledgeChunk(
            id="road-chunk",
            source="roads.md",
            title="Road Maintenance",
            section="Reporting",
            text="Report potholes and damaged roads.",
        ),
        KnowledgeChunk(
            id="water-chunk",
            source="water.md",
            title="Water Supply",
            section="Reporting",
            text="Report water supply problems.",
        ),
    ]


@pytest.fixture
def index(chunks):

    return build_index(
        chunks=chunks,
        embedder=FakeEmbedder(),
        fingerprint="test-fingerprint",
    )


def test_builds_embedding_index(index):

    assert index.embeddings.shape == (
        2, 3
    )

    assert len(index.chunks) == 2


def test_normalizes_vectors():

    normalized = normalize_vectors(
        np.array(
            [[3.0, 4.0]],
            dtype=np.float32,
        )
    )

    assert np.allclose(
        normalized,
        [[0.6, 0.8]],
    )


def test_rejects_invalid_embeddings():

    with pytest.raises(ValueError):

        normalize_vectors(
            np.array(
                [[np.nan, 1.0]]
            )
        )


def test_rejects_zero_embeddings():

    with pytest.raises(ValueError):

        normalize_vectors(
            np.array(
                [[0.0, 0.0]]
            )
        )


def test_saves_and_loads_index(
    tmp_path,
    index,
):

    save_index(
        index,
        tmp_path,
    )

    loaded = load_index(
        tmp_path
    )

    assert loaded.chunks == index.chunks

    assert loaded.fingerprint == (
        "test-fingerprint"
    )

    assert np.allclose(
        loaded.embeddings,
        index.embeddings,
    )


def test_retrieves_relevant_road_chunk(index):

    retriever = KnowledgeRetriever(
        index,
        FakeEmbedder(),
    )

    results = retriever.search(
        "How do I report a pothole?"
    )

    assert len(results) == 1

    assert results[0].chunk.id == (
        "road-chunk"
    )

    assert results[0].score == pytest.approx(
        1.0
    )


def test_retrieves_relevant_water_chunk(index):

    retriever = KnowledgeRetriever(
        index,
        FakeEmbedder(),
    )

    results = retriever.search(
        "Water supply interrupted."
    )

    assert results[0].chunk.id == (
        "water-chunk"
    )


def test_returns_no_unrelated_results(index):

    retriever = KnowledgeRetriever(
        index,
        FakeEmbedder(),
    )

    results = retriever.search(
        "Explain quantum mechanics."
    )

    assert results == []


def test_respects_top_k(index):

    retriever = KnowledgeRetriever(
        index,
        FakeEmbedder(),
    )

    results = retriever.search(
        "Road maintenance",
        top_k=1,
        min_score=0,
    )

    assert len(results) == 1


def test_rejects_model_mismatch(index):

    embedder = FakeEmbedder()

    embedder.model_name = (
        "different-model"
    )

    with pytest.raises(ValueError):

        KnowledgeRetriever(
            index,
            embedder,
        )