import json

from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from backend.app.knowledge.chunking import (
    KnowledgeChunk,
    CHUNK_WORDS,
    CHUNK_OVERLAP,
)

from backend.app.knowledge.embeddings import (
    EmbeddingProvider,
)


DEFAULT_INDEX_DIRECTORY = (
    Path(__file__).resolve().parents[2]
    / "knowledge_artifacts"
)

INDEX_VERSION = 1


@dataclass(frozen=True)
class KnowledgeIndex:
    chunks: list[KnowledgeChunk]
    embeddings: np.ndarray
    model_name: str
    fingerprint: str


def normalize_vectors(
    vectors: np.ndarray,
) -> np.ndarray:

    vectors = np.asarray(
        vectors,
        dtype=np.float32,
    )

    if (
        vectors.ndim != 2
        or vectors.shape[0] == 0
        or vectors.shape[1] == 0
    ):
        raise ValueError(
            "Invalid embedding matrix."
        )

    if not np.isfinite(vectors).all():
        raise ValueError(
            "Embeddings contain invalid values."
        )

    norms = np.linalg.norm(
        vectors,
        axis=1,
        keepdims=True,
    )

    if np.any(norms <= 0):
        raise ValueError(
            "Embeddings contain zero vectors."
        )

    return vectors / norms


def build_index(
    chunks: list[KnowledgeChunk],
    embedder: EmbeddingProvider,
    fingerprint: str,
) -> KnowledgeIndex:

    if not chunks:
        raise ValueError(
            "Cannot index an empty knowledge base."
        )

    texts = [
        (
            f"{chunk.title}\n"
            f"{chunk.section}\n"
            f"{chunk.text}"
        )
        for chunk in chunks
    ]

    vectors = normalize_vectors(
        embedder.encode(texts)
    )

    if len(vectors) != len(chunks):
        raise ValueError(
            "Embedding count does not match chunks."
        )

    return KnowledgeIndex(
        chunks=chunks,
        embeddings=vectors,
        model_name=embedder.model_name,
        fingerprint=fingerprint,
    )


def save_index(
    index: KnowledgeIndex,
    directory: Path = DEFAULT_INDEX_DIRECTORY,
) -> None:

    directory = Path(directory)

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    metadata = {
        "version": INDEX_VERSION,
        "model_name": index.model_name,
        "fingerprint": index.fingerprint,
        "chunk_words": CHUNK_WORDS,
        "chunk_overlap": CHUNK_OVERLAP,
        "chunks": [
            asdict(chunk)
            for chunk in index.chunks
        ],
    }

    target = directory / "knowledge_index.npz"
    temporary = directory / "knowledge_index.tmp"

    try:
        with temporary.open("wb") as file:

            np.savez_compressed(
                file,
                embeddings=index.embeddings,
                metadata=np.array(
                    json.dumps(
                        metadata,
                        ensure_ascii=False,
                    )
                ),
            )

        temporary.replace(target)

    finally:
        temporary.unlink(missing_ok=True)


def load_index(
    directory: Path = DEFAULT_INDEX_DIRECTORY,
) -> KnowledgeIndex:

    path = (
        Path(directory)
        / "knowledge_index.npz"
    )

    if not path.is_file():
        raise FileNotFoundError(
            "Knowledge index has not been built."
        )

    with np.load(
        path,
        allow_pickle=False,
    ) as artifact:

        vectors = normalize_vectors(
            artifact["embeddings"]
        )

        metadata = json.loads(
            str(
                artifact["metadata"].item()
            )
        )

    if metadata["version"] != INDEX_VERSION:
        raise ValueError(
            "Unsupported knowledge index version."
        )

    if (
        metadata["chunk_words"] != CHUNK_WORDS
        or metadata["chunk_overlap"]
        != CHUNK_OVERLAP
    ):
        raise ValueError(
            "Knowledge chunk configuration changed."
        )

    chunks = [
        KnowledgeChunk(**item)
        for item in metadata["chunks"]
    ]

    if len(chunks) != len(vectors):
        raise ValueError(
            "Corrupted knowledge index."
        )

    if len({
        chunk.id
        for chunk in chunks
    }) != len(chunks):
        raise ValueError(
            "Duplicate knowledge chunk IDs."
        )

    return KnowledgeIndex(
        chunks=chunks,
        embeddings=vectors,
        model_name=metadata["model_name"],
        fingerprint=metadata["fingerprint"],
    )