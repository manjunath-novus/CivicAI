"""Tests for ML dataset generation and NLP preprocessing."""

from collections import Counter

import pytest

from backend.app.ml.preprocessing import (
    normalize_text,
    tokenize_text,
    is_valid_text
)

from backend.app.ml.dataset import (
    generate_records,
    validate_records,
    save_dataset,
    load_dataset
)

from backend.app.models import ComplaintCategory


# Tests 1-5


@pytest.mark.parametrize(
    "original,expected",
    [
        (
            "GARBAGE ON ROAD",
            "garbage on road"
        ),
        (
            "  Broken    streetlight  ",
            "broken streetlight"
        ),
        (
            "Pothole!!! Near school.",
            "pothole near school"
        ),
        (
            "water_supply",
            "water supply"
        ),
        (
            "Report https://example.com pothole",
            "report pothole"
        )
    ]
)
def test_text_normalization(
    original,
    expected
):

    assert normalize_text(original) == expected


# Test 6


def test_negation_preserved():

    result = normalize_text(
        "There is NO water supply"
    )

    assert "no" in result.split()


# Test 7


def test_unicode_text_preserved():

    text = "ಕನ್ನಡ"

    assert normalize_text(text) == text


# Test 8


def test_tokenization():

    assert tokenize_text(
        "Broken street light!"
    ) == [
        "broken",
        "street",
        "light"
    ]


# Tests 9-11


@pytest.mark.parametrize(
    "text",
    ["", "   ", "!!!"]
)
def test_invalid_text(text):

    assert is_valid_text(text) is False


# Test 12


def test_valid_text():

    assert is_valid_text(
        "Large pothole on main road"
    ) is True


# Test 13


def test_non_string_input():

    with pytest.raises(TypeError):

        normalize_text(None)


# Test 14


def test_dataset_size():

    records = generate_records()

    assert len(records) == 320


# Test 15


def test_all_categories_present():

    records = generate_records()

    actual = {
        record["category"]
        for record in records
    }

    expected = {
        category.value
        for category in ComplaintCategory
    }

    assert actual == expected


# Test 16


def test_balanced_dataset():

    counts = validate_records(
        generate_records()
    )

    assert len(counts) == 8

    assert all(
        count == 40
        for count in counts.values()
    )


# Test 17


def test_dataset_group_integrity():

    records = generate_records()

    groups = Counter(
        record["group_id"]
        for record in records
    )

    assert len(groups) == 80

    assert all(
        count == 4
        for count in groups.values()
    )

    for group_id in groups:

        categories = {
            record["category"]
            for record in records
            if record["group_id"] == group_id
        }

        assert len(categories) == 1


# Test 18


def test_duplicate_records_rejected():

    records = generate_records()

    records.append(
        records[0].copy()
    )

    with pytest.raises(
        ValueError,
        match="Duplicate complaint text"
    ):

        validate_records(records)


# Test 19


def test_invalid_category_rejected():

    records = generate_records()

    records[0]["category"] = "invalid"

    with pytest.raises(
        ValueError,
        match="Invalid category"
    ):

        validate_records(records)


# Test 20


def test_dataset_csv_roundtrip(tmp_path):

    records = generate_records()

    path = tmp_path / "complaints.csv"

    saved_path = save_dataset(
        records,
        path
    )

    assert saved_path.exists()

    loaded = load_dataset(path)

    assert loaded == records

    assert all(
        record["source"] == "synthetic"
        for record in loaded
    )