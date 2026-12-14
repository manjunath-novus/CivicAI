"""Tests for hybrid ML complaint prediction."""

from types import SimpleNamespace

import numpy as np
import pytest

from backend.app.ml import prediction

from backend.app.ml.prediction import (
    predict_category
)

from backend.app.models import ComplaintCategory

from backend.app.schemas.prediction import (
    PredictionResponse
)

from backend.app.services import chatbot_service


# ==========================================
# CONTROLLED MODEL FOR TESTING
# ==========================================


class FakeVectorizer:

    def __init__(self, known=True):

        self.known = known

    def transform(self, texts):

        return SimpleNamespace(
            nnz=1 if self.known else 0
        )


class FakeModel:

    def __init__(
        self,
        confidence=0.75,
        known=True
    ):

        self.confidence = confidence

        self.classes_ = np.array([
            category.value
            for category in ComplaintCategory
        ])

        self.named_steps = {
            "tfidf": FakeVectorizer(known)
        }

    def predict_proba(self, texts):

        count = len(self.classes_)

        remaining = (
            1 - self.confidence
        ) / (count - 1)

        probabilities = np.full(
            count,
            remaining
        )

        index = list(
            self.classes_
        ).index("streetlight")

        probabilities[index] = (
            self.confidence
        )

        return np.array([
            probabilities
        ])


def fake_bundle(
    confidence=0.75,
    known=True
):

    return {

        "model": FakeModel(
            confidence=confidence,
            known=known
        ),

        "model_name": "logistic_regression",

        "model_version": "1.0.0",

        "labels": [
            category.value
            for category in ComplaintCategory
        ]
    }


def headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


API_URL = "/api/v1/predictions/category"

CHATBOT_URL = "/api/v1/chatbot/conversations"


# ==========================================
# TESTS 1-8: RULE-BASED CLASSIFICATION
# ==========================================


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Large pothole", "pothole"),
        ("Garbage on road", "garbage"),
        ("Broken streetlight", "streetlight"),
        ("No water supply", "water_supply"),
        ("Blocked drain", "drainage"),
        ("Dirty public toilet", "sanitation"),
        ("Damaged public property", "public_property"),
        ("other", "other")
    ]
)
def test_rule_predictions(
    text,
    expected,
    monkeypatch
):

    def unexpected_model_load():

        pytest.fail(
            "Rule prediction should not load ML model."
        )

    monkeypatch.setattr(
        prediction,
        "load_model",
        unexpected_model_load
    )

    result = predict_category(text)

    assert result.category == expected

    assert result.source == "rule"

    assert result.confidence is None

    assert result.requires_confirmation


# ==========================================
# TEST 9: ML FALLBACK
# ==========================================


def test_ml_prediction(monkeypatch):

    monkeypatch.setattr(
        prediction,
        "load_model",
        lambda: fake_bundle()
    )

    result = predict_category(
        "The entire lane is dark after sunset"
    )

    assert result.category == "streetlight"

    assert result.source == "ml"

    assert result.confidence == pytest.approx(
        0.75
    )

    assert result.requires_confirmation


# ==========================================
# TEST 10: LOW CONFIDENCE
# ==========================================


def test_low_confidence_clarification(
    monkeypatch
):

    monkeypatch.setattr(
        prediction,
        "load_model",
        lambda: fake_bundle(
            confidence=0.20
        )
    )

    result = predict_category(
        "Something is wrong nearby"
    )

    assert result.category is None

    assert result.source == "clarification"


# ==========================================
# TEST 11: MISSING MODEL
# ==========================================


def test_missing_model_fallback(monkeypatch):

    monkeypatch.setattr(
        prediction,
        "load_model",
        lambda: None
    )

    result = predict_category(
        "Something is wrong nearby"
    )

    assert result.category is None

    assert result.source == "clarification"


# ==========================================
# TEST 12: UNKNOWN VOCABULARY
# ==========================================


def test_unknown_vocabulary(monkeypatch):

    monkeypatch.setattr(
        prediction,
        "load_model",
        lambda: fake_bundle(
            known=False
        )
    )

    result = predict_category(
        "xyzabcdef"
    )

    assert result.category is None

    assert result.source == "clarification"


# ==========================================
# TEST 13: INVALID TEXT
# ==========================================


def test_invalid_prediction_text():

    result = predict_category("!!!")

    assert result.category is None

    assert result.source == "clarification"


# ==========================================
# TEST 14: PREDICTION FAILURE
# ==========================================


def test_prediction_failure_fallback(
    monkeypatch
):

    bundle = fake_bundle()

    def failing_prediction(texts):

        raise RuntimeError(
            "Simulated model failure"
        )

    monkeypatch.setattr(
        bundle["model"],
        "predict_proba",
        failing_prediction
    )

    monkeypatch.setattr(
        prediction,
        "load_model",
        lambda: bundle
    )

    result = predict_category(
        "Something is wrong nearby"
    )

    assert result.category is None

    assert result.source == "clarification"


# ==========================================
# TEST 15: UNAUTHENTICATED API
# ==========================================


def test_prediction_requires_authentication(
    auth_client
):

    response = auth_client.post(

        API_URL,

        json={
            "text": "Large pothole"
        }
    )

    assert response.status_code == 401


# ==========================================
# TEST 16: ADMIN ACCESS DENIED
# ==========================================


def test_prediction_admin_access_denied(
    auth_client,
    admin_token
):

    response = auth_client.post(

        API_URL,

        json={
            "text": "Large pothole"
        },

        headers=headers(admin_token)
    )

    assert response.status_code == 403


# ==========================================
# TEST 17: AUTHENTICATED PREDICTION
# ==========================================


def test_prediction_api(
    auth_client,
    citizen_token
):

    response = auth_client.post(

        API_URL,

        json={
            "text": "Large pothole"
        },

        headers=headers(citizen_token)
    )

    assert response.status_code == 200

    result = response.json()

    assert result["category"] == "pothole"

    assert result["source"] == "rule"

    assert result["requires_confirmation"]


# ==========================================
# TEST 18: REQUEST VALIDATION
# ==========================================


def test_invalid_prediction_request(
    auth_client,
    citizen_token
):

    response = auth_client.post(

        API_URL,

        json={
            "text": " "
        },

        headers=headers(citizen_token)
    )

    assert response.status_code == 422


# ==========================================
# TEST 19: PROTECTED REQUEST FIELDS
# ==========================================


def test_prediction_protected_fields(
    auth_client,
    citizen_token
):

    response = auth_client.post(

        API_URL,

        json={
            "text": "Large pothole",
            "category": "garbage"
        },

        headers=headers(citizen_token)
    )

    assert response.status_code == 422


# ==========================================
# TEST 20: CHATBOT ML CONFIRMATION
# ==========================================


def test_chatbot_ml_requires_category_selection(
    auth_client,
    citizen_token,
    monkeypatch
):

    def mock_prediction(text):

        return PredictionResponse(

            category="streetlight",

            source="ml",

            confidence=0.75,

            requires_confirmation=True,

            message="Suggested streetlight."
        )

    monkeypatch.setattr(
        chatbot_service,
        "predict_category",
        mock_prediction
    )

    auth_headers = headers(citizen_token)

    response = auth_client.post(

        CHATBOT_URL,

        json={},

        headers=auth_headers
    )

    assert response.status_code == 201

    session_id = response.json()["session_id"]

    message_url = (
        f"{CHATBOT_URL}/{session_id}/messages"
    )

    response = auth_client.post(

        message_url,

        json={
            "message": (
                "Report a lane that is dark "
                "after sunset"
            )
        },

        headers=auth_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["state"] == "collecting"

    assert result["collected_data"]["category"] is None

    assert "category" in result["missing_fields"]

    assert "streetlight" in result["reply"]

    assert result["complaint_id"] is None

    # Citizen explicitly selects the category.

    response = auth_client.post(

        message_url,

        json={
            "message": "streetlight"
        },

        headers=auth_headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["collected_data"]["category"] == (
        "streetlight"
    )

    assert "category" not in result["missing_fields"]

    assert result["complaint_id"] is None