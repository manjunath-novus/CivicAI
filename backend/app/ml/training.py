"""Train and evaluate CivicAI complaint classification models."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import scipy
import sklearn

from sklearn.feature_extraction.text import (
    TfidfVectorizer
)

from sklearn.linear_model import (
    LogisticRegression
)

from sklearn.naive_bayes import (
    MultinomialNB
)

from sklearn.pipeline import Pipeline

from sklearn.model_selection import (
    train_test_split,
    StratifiedGroupKFold,
    cross_val_score
)

from .dataset import (
    DATASET_PATH,
    load_dataset,
    validate_records
)

from .preprocessing import normalize_text

from .evaluation import (
    evaluate_predictions,
    print_evaluation
)


RANDOM_STATE = 42

TEST_SIZE = 0.2

ARTIFACT_DIR = (
    Path(__file__).resolve().parents[2]
    / "ml_artifacts"
)

MODEL_PATH = (
    ARTIFACT_DIR
    / "complaint_classifier.joblib"
)

REPORT_PATH = (
    ARTIFACT_DIR
    / "evaluation_report.json"
)


# ==========================================
# GROUP-AWARE DATASET SPLIT
# ==========================================


def split_dataset(
    records: list[dict],
    random_state: int = RANDOM_STATE
):

    validate_records(records)

    group_labels = {}

    for record in records:

        group_labels[
            record["group_id"]
        ] = record["category"]

    groups = sorted(group_labels)

    labels = [
        group_labels[group]
        for group in groups
    ]

    train_groups, test_groups = (
        train_test_split(
            groups,
            test_size=TEST_SIZE,
            random_state=random_state,
            stratify=labels
        )
    )

    train_group_set = set(train_groups)

    test_group_set = set(test_groups)

    if train_group_set & test_group_set:

        raise RuntimeError(
            "Dataset group leakage detected."
        )

    train_records = [

        record

        for record in records

        if record["group_id"]
        in train_group_set
    ]

    test_records = [

        record

        for record in records

        if record["group_id"]
        in test_group_set
    ]

    return train_records, test_records


# ==========================================
# ML PIPELINE CONSTRUCTION
# ==========================================


def build_models(
    random_state: int = RANDOM_STATE
) -> dict:

    def vectorizer():

        return TfidfVectorizer(

            preprocessor=normalize_text,

            lowercase=False,

            ngram_range=(1, 2),

            min_df=1,

            sublinear_tf=True
        )

    return {

        "logistic_regression": Pipeline([

            (
                "tfidf",
                vectorizer()
            ),

            (
                "classifier",
                LogisticRegression(
                    max_iter=1000,
                    random_state=random_state
                )
            )
        ]),

        "multinomial_naive_bayes": Pipeline([

            (
                "tfidf",
                vectorizer()
            ),

            (
                "classifier",
                MultinomialNB(alpha=1.0)
            )
        ])
    }


# ==========================================
# DATASET FINGERPRINT
# ==========================================


def dataset_fingerprint(records: list[dict]):

    serialized = json.dumps(
        records,
        sort_keys=True,
        ensure_ascii=False
    ).encode("utf-8")

    return hashlib.sha256(
        serialized
    ).hexdigest()


# ==========================================
# MODEL TRAINING AND SELECTION
# ==========================================


def train_models(
    records: list[dict],
    random_state: int = RANDOM_STATE
):

    train_records, test_records = (
        split_dataset(
            records,
            random_state=random_state
        )
    )

    X_train = [
        record["text"]
        for record in train_records
    ]

    y_train = [
        record["category"]
        for record in train_records
    ]

    train_groups = [
        record["group_id"]
        for record in train_records
    ]

    X_test = [
        record["text"]
        for record in test_records
    ]

    y_test = [
        record["category"]
        for record in test_records
    ]

    cross_validator = StratifiedGroupKFold(
        n_splits=4,
        shuffle=True,
        random_state=random_state
    )

    models = build_models(
        random_state=random_state
    )

    comparison = {}

    # Compare models using training data only.

    for name, model in models.items():

        scores = cross_val_score(

            model,

            X_train,

            y_train,

            groups=train_groups,

            cv=cross_validator,

            scoring="f1_macro",

            error_score="raise",

            n_jobs=1
        )

        comparison[name] = {

            "fold_scores": [
                float(score)
                for score in scores
            ],

            "mean_macro_f1": float(
                scores.mean()
            ),

            "std_macro_f1": float(
                scores.std()
            )
        }

    # Select the best model without using
    # the held-out test partition.

    selected_name = max(

        comparison,

        key=lambda name: (
            comparison[name]["mean_macro_f1"]
        )
    )

    selected_model = models[selected_name]

    # Fit the selected pipeline on all
    # training records.

    selected_model.fit(
        X_train,
        y_train
    )

    # Evaluate once on unseen test groups.

    predictions = selected_model.predict(
        X_test
    )

    evaluation = evaluate_predictions(
        y_test,
        predictions
    )

    errors = []

    for record, predicted in zip(
        test_records,
        predictions
    ):

        if record["category"] != predicted:

            errors.append({

                "text": record["text"],

                "actual": record["category"],

                "predicted": str(predicted),

                "group_id": record["group_id"]
            })

    report = {

        "model_version": "1.0.0",

        "trained_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "dataset_source": "synthetic",

        "dataset_sha256": (
            dataset_fingerprint(records)
        ),

        "random_state": random_state,

        "total_samples": len(records),

        "training_samples": len(train_records),

        "testing_samples": len(test_records),

        "training_groups": len(
            set(train_groups)
        ),

        "testing_groups": len({

            record["group_id"]

            for record in test_records
        }),

        "train_group_ids": sorted(
            set(train_groups)
        ),

        "test_group_ids": sorted({

            record["group_id"]

            for record in test_records
        }),

        "cross_validation_folds": 4,

        "selection_metric": "macro_f1",

        "model_comparison": comparison,

        "selected_model": selected_name,

        "evaluation": evaluation,

        "misclassified_samples": errors,

        "versions": {

            "scikit_learn": sklearn.__version__,

            "joblib": joblib.__version__,

            "numpy": np.__version__,

            "scipy": scipy.__version__
        }
    }

    return selected_model, report


# ==========================================
# MODEL AND REPORT PERSISTENCE
# ==========================================


def save_artifacts(
    model,
    report: dict,
    artifact_dir: Path = ARTIFACT_DIR
):

    artifact_dir = Path(artifact_dir)

    artifact_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = (
        artifact_dir
        / "complaint_classifier.joblib"
    )

    report_path = (
        artifact_dir
        / "evaluation_report.json"
    )

    bundle = {

        "model": model,

        "model_name": report["selected_model"],

        "model_version": report["model_version"],

        "labels": [

            str(label)

            for label in model.classes_
        ],

        "dataset_sha256": report[
            "dataset_sha256"
        ],

        "versions": report["versions"]
    }

    joblib.dump(
        bundle,
        model_path,
        compress=3
    )

    with report_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    return model_path, report_path


# ==========================================
# TRAINING COMMAND
# ==========================================


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Train CivicAI complaint classifiers."
        )
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATASET_PATH
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ARTIFACT_DIR
    )

    args = parser.parse_args()

    records = load_dataset(
        args.dataset
    )

    print("CivicAI Complaint Classifier")

    print("=" * 50)

    print(
        f"Dataset records: {len(records)}"
    )

    model, report = train_models(
        records
    )

    print(
        "Training samples:",
        report["training_samples"]
    )

    print(
        "Testing samples:",
        report["testing_samples"]
    )

    print(
        "Training groups:",
        report["training_groups"]
    )

    print(
        "Testing groups:",
        report["testing_groups"]
    )

    print("\nCross-validation model comparison")

    print("-" * 50)

    for name, scores in (
        report["model_comparison"].items()
    ):

        print(
            f"{name}: "
            f"{scores['mean_macro_f1']:.4f} "
            f"(std: {scores['std_macro_f1']:.4f})"
        )

    print(
        "\nSelected model:",
        report["selected_model"]
    )

    print_evaluation(
        report["evaluation"]
    )

    model_path, report_path = (
        save_artifacts(
            model,
            report,
            args.output_dir
        )
    )

    print("\nGenerated artifacts")

    print("-" * 50)

    print(f"Model: {model_path}")

    print(f"Report: {report_path}")


if __name__ == "__main__":

    main()