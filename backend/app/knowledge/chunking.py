import hashlib
import re

from dataclasses import dataclass

from backend.app.knowledge.documents import (
    KnowledgeDocument,
)


CHUNK_WORDS = 100
CHUNK_OVERLAP = 20


@dataclass(frozen=True)
class KnowledgeChunk:
    id: str
    source: str
    title: str
    section: str
    text: str


def split_sections(
    content: str,
) -> list[tuple[str, str]]:

    sections = []

    current_heading = "Overview"
    lines = []

    def append_section():
        text = " ".join(
            " ".join(lines).split()
        ).strip()

        if text:
            sections.append(
                (current_heading, text)
            )

    for line in content.splitlines():

        stripped = line.strip()

        if stripped.startswith("# "):
            continue

        if re.match(
            r"^#{2,6}\s+",
            stripped,
        ):
            append_section()

            current_heading = re.sub(
                r"^#{2,6}\s+",
                "",
                stripped,
            )

            lines = []

        elif stripped:
            lines.append(stripped)

    append_section()

    return sections


def chunk_document(
    document: KnowledgeDocument,
    chunk_words: int = CHUNK_WORDS,
    overlap: int = CHUNK_OVERLAP,
) -> list[KnowledgeChunk]:

    if chunk_words < 1:
        raise ValueError(
            "Chunk size must be positive."
        )

    if overlap < 0 or overlap >= chunk_words:
        raise ValueError(
            "Invalid chunk overlap."
        )

    chunks = []

    for section_index, (section, text) in enumerate(
        split_sections(document.content)
    ):
        words = text.split()

        start = 0

        while start < len(words):

            end = min(
                start + chunk_words,
                len(words),
            )

            chunk_text = " ".join(
                words[start:end]
            )

            identifier = hashlib.sha256(
                (
                    f"{document.source}:"
                    f"{section_index}:"
                    f"{start}:"
                    f"{chunk_text}"
                ).encode("utf-8")
            ).hexdigest()[:24]

            chunks.append(
                KnowledgeChunk(
                    id=identifier,
                    source=document.source,
                    title=document.title,
                    section=section,
                    text=chunk_text,
                )
            )

            if end == len(words):
                break

            start = end - overlap

    return chunks


def chunk_documents(
    documents: list[KnowledgeDocument],
) -> list[KnowledgeChunk]:

    chunks = []

    for document in documents:
        chunks.extend(
            chunk_document(document)
        )

    if not chunks:
        raise ValueError(
            "No knowledge chunks generated."
        )

    return chunks