import os

from backend.app.knowledge.documents import (
    corpus_fingerprint,
    load_documents,
)

from backend.app.knowledge.chunking import (
    chunk_documents,
)

from backend.app.knowledge.embeddings import (
    get_embedder,
)

from backend.app.knowledge.index import (
    DEFAULT_INDEX_DIRECTORY,
    build_index,
    save_index,
)


def main():

    # This is an explicit offline indexing command.
    # Allow initial model download if necessary.
    os.environ.setdefault(
        "CIVICAI_EMBEDDING_OFFLINE",
        "0",
    )

    documents = load_documents()

    chunks = chunk_documents(
        documents
    )

    fingerprint = corpus_fingerprint(
        documents
    )

    print(
        f"Loaded documents: {len(documents)}"
    )

    print(
        f"Generated chunks: {len(chunks)}"
    )

    embedder = get_embedder()

    print(
        f"Embedding model: "
        f"{embedder.model_name}"
    )

    index = build_index(
        chunks=chunks,
        embedder=embedder,
        fingerprint=fingerprint,
    )

    save_index(index)

    print(
        f"Embedding shape: "
        f"{index.embeddings.shape}"
    )

    print(
        f"Corpus fingerprint: {fingerprint}"
    )

    print(
        f"Index directory: "
        f"{DEFAULT_INDEX_DIRECTORY}"
    )

    print(
        "Knowledge index built successfully."
    )


if __name__ == "__main__":
    main()