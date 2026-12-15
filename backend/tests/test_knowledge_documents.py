import pytest

from backend.app.knowledge.documents import (
    KnowledgeDocument,
    load_documents,
    corpus_fingerprint,
)


def test_loads_markdown_document(tmp_path):

    path = tmp_path / "roads.md"

    path.write_text(
        "# Road Maintenance\n\n"
        "Report damaged roads.",
        encoding="utf-8",
    )

    documents = load_documents(
        tmp_path
    )

    assert len(documents) == 1

    assert documents[0].title == (
        "Road Maintenance"
    )

    assert documents[0].source == (
        "roads.md"
    )


def test_ignores_non_markdown_files(tmp_path):

    (tmp_path / "roads.md").write_text(
        "# Roads\n\nReport potholes.",
        encoding="utf-8",
    )

    (tmp_path / "private.txt").write_text(
        "Ignore this.",
        encoding="utf-8",
    )

    documents = load_documents(
        tmp_path
    )

    assert len(documents) == 1


def test_rejects_empty_directory(tmp_path):

    with pytest.raises(ValueError):

        load_documents(tmp_path)


def test_rejects_missing_directory(tmp_path):

    with pytest.raises(ValueError):

        load_documents(
            tmp_path / "missing"
        )


def test_skips_empty_documents(tmp_path):

    (tmp_path / "empty.md").write_text(
        "",
        encoding="utf-8",
    )

    (tmp_path / "roads.md").write_text(
        "# Roads\n\nReport potholes.",
        encoding="utf-8",
    )

    documents = load_documents(
        tmp_path
    )

    assert len(documents) == 1


def test_fingerprint_is_deterministic():

    documents = [
        KnowledgeDocument(
            source="roads.md",
            title="Roads",
            content="Report potholes.",
        )
    ]

    assert corpus_fingerprint(
        documents
    ) == corpus_fingerprint(
        documents
    )


def test_fingerprint_changes_with_content():

    first = KnowledgeDocument(
        source="roads.md",
        title="Roads",
        content="Original content.",
    )

    second = KnowledgeDocument(
        source="roads.md",
        title="Roads",
        content="Updated content.",
    )

    assert corpus_fingerprint(
        [first]
    ) != corpus_fingerprint(
        [second]
    )


def test_fingerprint_independent_of_order():

    first = KnowledgeDocument(
        "roads.md",
        "Roads",
        "Road maintenance.",
    )

    second = KnowledgeDocument(
        "water.md",
        "Water",
        "Water supply.",
    )

    assert corpus_fingerprint(
        [first, second]
    ) == corpus_fingerprint(
        [second, first]
    )