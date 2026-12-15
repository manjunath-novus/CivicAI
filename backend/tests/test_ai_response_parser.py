import json

import pytest

from backend.app.ai.response_parser import (
    InvalidGenerationError,
    parse_generated_answer,
)


def make_response(**updates):

    data = {
        "status": "answered",
        "answer": "Report potholes using CivicAI.",
        "source_ids": ["road-chunk"],
    }

    data.update(updates)

    return json.dumps(data)


def test_accepts_valid_cited_answer():

    parsed = parse_generated_answer(
        make_response(),
        {"road-chunk"},
    )

    assert parsed.status == "answered"

    assert parsed.source_ids == ["road-chunk"]


def test_accepts_insufficient_context():

    parsed = parse_generated_answer(
        make_response(
            status="insufficient_context",
            answer="Not enough information.",
            source_ids=[],
        ),
        {"road-chunk"},
    )

    assert parsed.status == "insufficient_context"


def test_rejects_unknown_source():

    with pytest.raises(
        InvalidGenerationError,
        match="unknown sources",
    ):
        parse_generated_answer(
            make_response(
                source_ids=["invented-source"],
            ),
            {"road-chunk"},
        )


def test_rejects_uncited_answer():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            make_response(source_ids=[]),
            {"road-chunk"},
        )


def test_rejects_duplicate_sources():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            make_response(
                source_ids=[
                    "road-chunk",
                    "road-chunk",
                ],
            ),
            {"road-chunk"},
        )


def test_rejects_malformed_json():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            "This is not JSON.",
            {"road-chunk"},
        )


def test_rejects_unexpected_response_fields():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            make_response(
                execute_action="delete complaint",
            ),
            {"road-chunk"},
        )


def test_rejects_blank_answer():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            make_response(answer=" "),
            {"road-chunk"},
        )


def test_rejects_excessively_long_response():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            "x" * 16001,
            {"road-chunk"},
        )


def test_rejects_citations_on_abstention():

    with pytest.raises(InvalidGenerationError):

        parse_generated_answer(
            make_response(
                status="insufficient_context",
            ),
            {"road-chunk"},
        )