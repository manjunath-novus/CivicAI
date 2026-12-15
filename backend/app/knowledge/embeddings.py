import os

from functools import lru_cache
from threading import Lock
from typing import Protocol

import numpy as np


EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DIMENSION = 384


class EmbeddingProvider(Protocol):

    @property
    def model_name(self) -> str:
        ...

    def encode(
        self,
        texts: list[str],
    ) -> np.ndarray:
        ...


class SentenceTransformerEmbedder:

    def __init__(self):

        from sentence_transformers import (
            SentenceTransformer,
        )

        offline = (
            os.getenv(
                "CIVICAI_EMBEDDING_OFFLINE",
                "1",
            )
            == "1"
        )

        self._model = SentenceTransformer(
            EMBEDDING_MODEL,
            device="cpu",
            local_files_only=offline,
            trust_remote_code=False,
        )

        self._lock = Lock()

    @property
    def model_name(self) -> str:
        return EMBEDDING_MODEL

    def encode(
        self,
        texts: list[str],
    ) -> np.ndarray:

        if not texts:
            raise ValueError(
                "Embedding input cannot be empty."
            )

        with self._lock:

            embeddings = self._model.encode(
                texts,
                batch_size=16,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

        return np.asarray(
            embeddings,
            dtype=np.float32,
        )


@lru_cache(maxsize=1)
def get_embedder() -> EmbeddingProvider:

    return SentenceTransformerEmbedder()