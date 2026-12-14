"""Schemas for municipal complaint classification."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints
)

from ..models import ComplaintCategory


class PredictionRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    text: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=5000
        )
    ]


class PredictionResponse(BaseModel):

    category: ComplaintCategory | None = None

    source: Literal["rule", "ml", "clarification"]

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    requires_confirmation: bool = True

    model_name: str | None = None

    model_version: str | None = None

    message: str