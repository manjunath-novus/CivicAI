"""Automated tests for complaint model training."""

import json

import joblib
import pytest

from collections import Counter

from sklearn.pipeline import Pipeline

from backend.app.ml.dataset import (
    generate_records
)

from backend.app.ml.training import (
    split_dataset,
    build_models,
    train_models,
    save_artifacts,
    dataset_fingerprint
)

from backend.app.ml.evaluation import (
    evaluate_predictions,
    LABELS
)


@pytest.fixture(scope="module")
def records():

    return generate_records()


@pytest.fixture(scope="module")
def trained_model(records):

    return train_models(records)


# Test 1


def test_training_testing_split_size(records):

    train, test = split_dataset(records)

    assert len(train) == 256

    assert len(test) == 64


# Test 2


def test_no_group_leakage(records):

    train, test = split_dataset(records)

    train_groups = {

        record["group_id"]

        for record in train
    }

    test_groups = {

        record["group_id"]

        for record in test
    }

    assert train_groups.isdisjoint(
        test_groups
    )

    assert len(train_groups) == 64

    assert len(test_groups) == 16


# Test 3


def test_no_text_overlap(records):

    train, test = split_dataset(records)

    train_text = {

        record["text"]

        for record in train
    }

    test_text = {

        record["text"]

        for record in test
    }

    assert train_text.isdisjoint(
        test_text
    )


# Test 4


def test_stratified_class_distribution(records):

    train, test = split_dataset(records)

    train_counts = Counter(

        record["category"]

        for record in train
    )

    test_counts = Counter(

        record["category"]

        for record in test
    )

    assert len(train_counts) == 8

    assert len(test_counts) == 8

    assert all(

        count == 32

        for count in train_counts.values()
    )

    assert all(

        count == 8

        for count in test_counts.values()
    )


# Test 5


def test_reproducible_split(records):

    first = split_dataset(
        records,
        random_state=42
    )

    second = split_dataset(
        records,
        random_state=42
    )

    assert first == second


# Test 6


def test_model_pipeline_construction():

    models = build_models()

    assert set(models) == {

        "logistic_regression",

        "multinomial_naive_bayes"
    }

    for pipeline in models.values():

        assert isinstance(
            pipeline,
            Pipeline
        )

        assert "tfidf" in (
            pipeline.named_steps
        )

        assert "classifier" in (
            pipeline.named_steps
        )


# Test 7


def test_selected_model_is_trained(
    trained_model
):

    model, report = trained_model

    assert len(model.classes_) == 8

    assert set(model.classes_) == set(
        LABELS
    )

    assert report["selected_model"] in {

        "logistic_regression",

        "multinomial_naive_bayes"
    }


# Test 8


def test_model_comparison_report(
    trained_model
):

    _, report = trained_model

    comparison = report[
        "model_comparison"
    ]

    assert len(comparison) == 2

    for result in comparison.values():

        assert len(
            result["fold_scores"]
        ) == 4

        assert (

            0 <= result["mean_macro_f1"] <= 1
        )

        assert result["std_macro_f1"] >= 0


# Test 9


def test_model_selection_uses_cv_score(
    trained_model
):

    _, report = trained_model

    comparison = report[
        "model_comparison"
    ]

    selected = report["selected_model"]

    best_score = max(

        result["mean_macro_f1"]

        for result in comparison.values()
    )

    assert comparison[selected][
        "mean_macro_f1"
    ] == best_score


# Test 10


def test_evaluation_metrics_are_valid(
    trained_model
):

    _, report = trained_model

    evaluation = report["evaluation"]

    for metric in [

        "accuracy",

        "macro_precision",

        "macro_recall",

        "macro_f1"
    ]:

        assert (

            0 <= evaluation[metric] <= 1
        )


# Test 11


def test_confusion_matrix_dimensions(
    trained_model
):

    _, report = trained_model

    matrix = report[
        "evaluation"
    ]["confusion_matrix"]

    assert len(matrix) == 8

    assert all(

        len(row) == 8

        for row in matrix
    )

    assert sum(

        sum(row)

        for row in matrix

    ) == 64


# Test 12


def test_classification_report_support(
    trained_model
):

    _, report = trained_model

    classification = report[
        "evaluation"
    ]["classification_report"]

    for label in LABELS:

        assert classification[label][
            "support"
        ] == 8


# Test 13


def test_prediction_returns_valid_category(
    trained_model
):

    model, _ = trained_model

    result = model.predict([

        "A dangerous pothole is present "
        "on the residential road."

    ])[0]

    assert result in LABELS


# Test 14


def test_prediction_probabilities(
    trained_model
):

    model, _ = trained_model

    probabilities = model.predict_proba([

        "The public streetlight is broken."

    ])[0]

    assert len(probabilities) == 8

    assert sum(probabilities) == (
        pytest.approx(1.0)
    )

    assert all(

        0 <= probability <= 1

        for probability in probabilities
    )


# Test 15


def test_model_artifact_roundtrip(
    trained_model,
    tmp_path
):

    model, report = trained_model

    model_path, report_path = (
        save_artifacts(
            model,
            report,
            tmp_path
        )
    )

    assert model_path.exists()

    assert report_path.exists()

    # Load only the locally generated artifact.

    bundle = joblib.load(model_path)

    loaded_model = bundle["model"]

    sample = [

        "Garbage has accumulated "
        "near our residential street."
    ]

    original = model.predict(sample)

    loaded = loaded_model.predict(sample)

    assert list(original) == list(loaded)


# Test 16


def test_report_json_roundtrip(
    trained_model,
    tmp_path
):

    model, report = trained_model

    _, report_path = save_artifacts(
        model,
        report,
        tmp_path
    )

    with report_path.open(
        encoding="utf-8"
    ) as file:

        loaded = json.load(file)

    assert loaded == report


# Test 17


def test_dataset_fingerprint(records):

    first = dataset_fingerprint(records)

    second = dataset_fingerprint(records)

    assert first == second

    assert len(first) == 64


# Test 18


def test_dataset_fingerprint_detects_changes(
    records
):

    modified = [

        record.copy()

        for record in records
    ]

    modified[0]["text"] += (
        " Additional description."
    )

    assert dataset_fingerprint(records) != (
        dataset_fingerprint(modified)
    )


# Test 19


def test_perfect_prediction_evaluation():

    report = evaluate_predictions(
        LABELS,
        LABELS
    )

    assert report["accuracy"] == 1.0

    assert report["macro_f1"] == 1.0


# Test 20


def test_report_contains_reproducibility_metadata(
    trained_model
):

    _, report = trained_model

    assert report["random_state"] == 42

    assert report["dataset_source"] == (
        "synthetic"
    )

    assert report["training_groups"] == 64

    assert report["testing_groups"] == 16

    assert report["cross_validation_folds"] == 4

    assert report["model_version"] == "1.0.0"

    assert "scikit_learn" in report[
        "versions"
    ]

    assert set(
        report["train_group_ids"]
    ).isdisjoint(
        report["test_group_ids"]
    )