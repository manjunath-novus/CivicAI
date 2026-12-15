import pytest

from backend.app.knowledge.documents import (
    KnowledgeDocument,
)

from backend.app.knowledge.chunking import (
    chunk_document,
    chunk_documents,
    split_sections,
)


def make_document(content):

    return KnowledgeDocument(
        source="roads.md",
        title="Road Maintenance",
        content=content,
    )


def test_preserves_section_headings():

    sections = split_sections(
        "# Roads\n\n"
        "## Reporting\n"
        "Report potholes.\n\n"
        "## Safety\n"
        "Avoid moving traffic."
    )

    assert sections == [
        ("Reporting", "Report potholes."),
        ("Safety", "Avoid moving traffic."),
    ]


def test_chunks_short_document():

    document = make_document(
        "# Roads\n\nReport potholes."
    )

    chunks = chunk_document(
        document
    )

    assert len(chunks) == 1

    assert chunks[0].text == (
        "Report potholes."
    )


def test_enforces_chunk_size():

    document = make_document(
        " ".join(
            f"word{i}"
            for i in range(30)
        )
    )

    chunks = chunk_document(
        document,
        chunk_words=10,
        overlap=2,
    )

    assert all(
        len(chunk.text.split()) <= 10
        for chunk in chunks
    )


def test_preserves_chunk_overlap():

    document = make_document(
        " ".join(
            f"word{i}"
            for i in range(20)
        )
    )

    chunks = chunk_document(
        document,
        chunk_words=10,
        overlap=2,
    )

    assert (
        chunks[0].text.split()[-2:]
        == chunks[1].text.split()[:2]
    )


def test_preserves_source_metadata():

    chunks = chunk_document(
        make_document(
            "## Reporting\nReport potholes."
        )
    )

    assert chunks[0].source == "roads.md"

    assert chunks[0].title == (
        "Road Maintenance"
    )

    assert chunks[0].section == (
        "Reporting"
    )


def test_generates_stable_chunk_ids():

    document = make_document(
        "Report potholes."
    )

    first = chunk_document(
        document
    )

    second = chunk_document(
        document
    )

    assert first[0].id == second[0].id


def test_rejects_invalid_overlap():

    with pytest.raises(ValueError):

        chunk_document(
            make_document("Road maintenance."),
            chunk_words=10,
            overlap=10,
        )


def test_rejects_empty_corpus():

    with pytest.raises(ValueError):

        chunk_documents([])