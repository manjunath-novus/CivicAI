import hashlib

from dataclasses import dataclass
from pathlib import Path


DEFAULT_KNOWLEDGE_DIRECTORY = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "knowledge"
)

MAX_DOCUMENT_BYTES = 256 * 1024
MAX_DOCUMENTS = 100


@dataclass(frozen=True)
class KnowledgeDocument:
    source: str
    title: str
    content: str


def load_documents(
    directory: Path = DEFAULT_KNOWLEDGE_DIRECTORY,
) -> list[KnowledgeDocument]:

    directory = Path(directory).resolve()

    if not directory.is_dir():
        raise ValueError(
            "Knowledge directory does not exist."
        )

    files = sorted(
        directory.glob("*.md")
    )

    if len(files) > MAX_DOCUMENTS:
        raise ValueError(
            "Knowledge document limit exceeded."
        )

    documents = []

    for path in files:

        if (
            not path.is_file()
            or path.is_symlink()
        ):
            continue

        if path.stat().st_size > MAX_DOCUMENT_BYTES:
            raise ValueError(
                f"Knowledge document is too large: "
                f"{path.name}"
            )

        content = path.read_text(
            encoding="utf-8"
        ).strip()

        if not content:
            continue

        title = path.stem.replace(
            "_", " "
        ).title()

        for line in content.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break

        documents.append(
            KnowledgeDocument(
                source=path.name,
                title=title,
                content=content,
            )
        )

    if not documents:
        raise ValueError(
            "No knowledge documents found."
        )

    return documents


def corpus_fingerprint(
    documents: list[KnowledgeDocument],
) -> str:

    digest = hashlib.sha256()

    for document in sorted(
        documents,
        key=lambda item: item.source,
    ):
        for value in (
            document.source,
            document.title,
            document.content,
        ):
            encoded = value.encode("utf-8")

            digest.update(
                len(encoded).to_bytes(
                    8,
                    byteorder="big",
                )
            )

            digest.update(encoded)

    return digest.hexdigest()