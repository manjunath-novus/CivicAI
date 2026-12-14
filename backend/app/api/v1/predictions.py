"""Authenticated municipal complaint prediction API."""

from typing import Annotated

from fastapi import APIRouter, Depends

from ...models import User

from ...ml.prediction import predict_category

from ...schemas.prediction import (
    PredictionRequest,
    PredictionResponse
)

from ..dependencies import require_citizen


router = APIRouter(

    prefix="/predictions",

    tags=["Machine Learning Predictions"]
)


CitizenUser = Annotated[
    User,
    Depends(require_citizen)
]


@router.post(
    "/category",
    response_model=PredictionResponse,
    summary="Suggest a municipal complaint category"
)
def predict_complaint_category(
    data: PredictionRequest,
    current_user: CitizenUser
):

    """
    Suggest a complaint category using hybrid
    rule-based and machine learning classification.

    This endpoint does not create a complaint
    or modify existing records.
    """

    return predict_category(data.text)