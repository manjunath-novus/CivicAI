from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
)

from backend.app.knowledge.documents import (
    corpus_fingerprint,
    load_documents,
)

from backend.app.knowledge.embeddings import (
    EmbeddingProvider,
    get_embedder,
)

from backend.app.knowledge.index import (
    KnowledgeIndex,
    load_index,
    normalize_vectors,
)


DEFAULT_TOP_K = 3
DEFAULT_MIN_SCORE = 0.35


@dataclass(frozen=True)
class SearchResult:
    chunk: KnowledgeChunk
    score: float


class KnowledgeRetriever:

    def __init__(
        self,
        index: KnowledgeIndex,
        embedder: EmbeddingProvider,
    ):

        if (
            index.model_name
            != embedder.model_name
        ):
            raise ValueError(
                "Embedding model does not match index."
            )

        self._index = index
        self._embedder = embedder

    @property
    def model_name(self) -> str:

        return self._index.model_name

    def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        min_score: float = DEFAULT_MIN_SCORE,
    ) -> list[SearchResult]:

        query = query.strip()

        if not query:
            raise ValueError(
                "Search query cannot be empty."
            )

        if not 1 <= top_k <= 10:
            raise ValueError(
                "Invalid search result limit."
            )

        if not 0 <= min_score <= 1:
            raise ValueError(
                "Invalid similarity threshold."
            )

        query_vectors = normalize_vectors(
            self._embedder.encode([query])
        )

        if query_vectors.shape[0] != 1:
            raise ValueError(
                "Expected a single query embedding."
            )

        if (
            query_vectors.shape[1]
            != self._index.embeddings.shape[1]
        ):
            raise ValueError(
                "Embedding dimension mismatch."
            )

        scores = (
            self._index.embeddings
            @ query_vectors[0]
        )

        scores = np.clip(
            scores,
            -1.0,
            1.0,
        )

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: (
                -float(scores[i]),
                self._index.chunks[i].id,
            ),
        )

        results = []

        for position in ranked_indices:

            score = float(
                scores[position]
            )

            if score < min_score:
                continue

            results.append(
                SearchResult(
                    chunk=self._index.chunks[
                        position
                    ],
                    score=score,
                )
            )

            if len(results) >= top_k:
                break

        return results


@lru_cache(maxsize=1)
def get_retriever() -> KnowledgeRetriever:

    documents = load_documents()

    fingerprint = corpus_fingerprint(
        documents
    )

    index = load_index()

    if index.fingerprint != fingerprint:
        raise ValueError(
            "Knowledge index is stale. "
            "Rebuild the knowledge index."
        )

    return KnowledgeRetriever(
        index=index,
        embedder=get_embedder(),
    )