"""Hybrid rule-based and ML complaint classification."""

import logging
from functools import lru_cache
from pathlib import Path

import joblib

from ..models import ComplaintCategory

from ..schemas.prediction import PredictionResponse

from ..services.intent_service import IntentService

from .preprocessing import is_valid_text


logger = logging.getLogger(__name__)


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "ml_artifacts"
    / "complaint_classifier.joblib"
)


# Experimental suggestion threshold.
# This is not a calibrated accuracy guarantee.

MIN_CONFIDENCE = 0.25


@lru_cache(maxsize=1)
def load_model():

    if not MODEL_PATH.is_file():

        logger.warning(
            "ML model unavailable. "
            "Using rule-based classification."
        )

        return None

    try:

        # Load only a trusted, locally generated model.

        bundle = joblib.load(MODEL_PATH)

        required_keys = {
            "model",
            "model_name",
            "model_version",
            "labels"
        }

        if not isinstance(bundle, dict):

            raise ValueError(
                "Invalid model artifact."
            )

        if not required_keys.issubset(bundle):

            raise ValueError(
                "Incomplete model artifact."
            )

        model = bundle["model"]

        expected_categories = {
            category.value
            for category in ComplaintCategory
        }

        actual_categories = {
            str(label)
            for label in model.classes_
        }

        if actual_categories != expected_categories:

            raise ValueError(
                "Model categories do not match "
                "application categories."
            )

        if not callable(
            getattr(model, "predict_proba", None)
        ):

            raise ValueError(
                "Model does not support probabilities."
            )

        logger.info(
            "Complaint classifier loaded: %s",
            bundle["model_name"]
        )

        return bundle

    except Exception:

        logger.exception(
            "Failed to load complaint classifier."
        )

        return None


def clarification_response(
    confidence: float | None = None
) -> PredictionResponse:

    return PredictionResponse(

        category=None,

        source="clarification",

        confidence=confidence,

        requires_confirmation=True,

        message=(
            "Please select the complaint category "
            "or provide more information."
        )
    )


def predict_category(
    text: str
) -> PredictionResponse:

    if not is_valid_text(text):

        return clarification_response()

    # Prefer unambiguous deterministic rules.

    rule_category = (
        IntentService().detect_category(text)
    )

    if rule_category is not None:

        return PredictionResponse(

            category=rule_category,

            source="rule",

            confidence=None,

            requires_confirmation=True,

            message=(
                f"Recognized category: "
                f"{rule_category.value}."
            )
        )

    # Use ML only as an advisory fallback.

    bundle = load_model()

    if bundle is None:

        return clarification_response()

    try:

        model = bundle["model"]

        # Avoid predicting from completely
        # unknown vocabulary.

        vectorizer = model.named_steps["tfidf"]

        features = vectorizer.transform([text])

        if features.nnz == 0:

            return clarification_response()

        probabilities = model.predict_proba(
            [text]
        )[0]

        best_index = int(
            probabilities.argmax()
        )

        confidence = float(
            probabilities[best_index]
        )

        if confidence < MIN_CONFIDENCE:

            return clarification_response(
                confidence=confidence
            )

        category = ComplaintCategory(
            str(model.classes_[best_index])
        )

        return PredictionResponse(

            category=category,

            source="ml",

            confidence=confidence,

            requires_confirmation=True,

            model_name=bundle["model_name"],

            model_version=bundle["model_version"],

            message=(
                f"Suggested category: "
                f"{category.value}. "
                "Please confirm the correct category."
            )
        )

    except Exception:

        logger.exception(
            "ML complaint prediction failed."
        )

        return clarification_response()