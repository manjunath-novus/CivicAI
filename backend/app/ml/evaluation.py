"""Evaluation utilities for complaint classification models."""

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

from ..models import ComplaintCategory


LABELS = [
    category.value
    for category in ComplaintCategory
]


def evaluate_predictions(
    y_true,
    y_pred
) -> dict:

    return {

        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),

        "macro_precision": float(
            precision_score(
                y_true,
                y_pred,
                labels=LABELS,
                average="macro",
                zero_division=0
            )
        ),

        "macro_recall": float(
            recall_score(
                y_true,
                y_pred,
                labels=LABELS,
                average="macro",
                zero_division=0
            )
        ),

        "macro_f1": float(
            f1_score(
                y_true,
                y_pred,
                labels=LABELS,
                average="macro",
                zero_division=0
            )
        ),

        "classification_report": (
            classification_report(
                y_true,
                y_pred,
                labels=LABELS,
                output_dict=True,
                zero_division=0
            )
        ),

        "confusion_matrix": (
            confusion_matrix(
                y_true,
                y_pred,
                labels=LABELS
            ).tolist()
        ),

        "labels": LABELS
    }


def print_evaluation(report: dict):

    print("\nFinal held-out test results")

    print("-" * 50)

    for metric in [
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1"
    ]:

        print(
            f"{metric:20}: "
            f"{report[metric]:.4f}"
        )

    print("\nPer-category performance")

    print("-" * 65)

    print(
        f"{'Category':20}"
        f"{'Precision':>11}"
        f"{'Recall':>10}"
        f"{'F1':>10}"
        f"{'Support':>10}"
    )

    for label in LABELS:

        scores = report[
            "classification_report"
        ][label]

        print(
            f"{label:20}"
            f"{scores['precision']:11.3f}"
            f"{scores['recall']:10.3f}"
            f"{scores['f1-score']:10.3f}"
            f"{int(scores['support']):10d}"
        )