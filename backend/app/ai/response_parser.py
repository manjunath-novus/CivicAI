from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)


MAX_GENERATED_RESPONSE_CHARS = 16000


class InvalidGenerationError(ValueError):
    """Generated answer does not satisfy the contract."""


class GeneratedAnswer(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    status: Literal[
        "answered",
        "insufficient_context",
    ]

    answer: str = Field(
        min_length=1,
        max_length=4000,
    )

    source_ids: list[str] = Field(
        max_length=5,
    )

    @model_validator(mode="after")
    def validate_status(self):

        if (
            self.status == "answered"
            and not self.source_ids
        ):
            raise ValueError(
                "Answered responses require citations."
            )

        if (
            self.status == "insufficient_context"
            and self.source_ids
        ):
            raise ValueError(
                "Insufficient context cannot cite sources."
            )

        if len(set(self.source_ids)) != len(
            self.source_ids
        ):
            raise ValueError(
                "Duplicate source citations."
            )

        return self


def parse_generated_answer(
    raw_response: str,
    allowed_source_ids: set[str],
) -> GeneratedAnswer:

    if len(raw_response) > MAX_GENERATED_RESPONSE_CHARS:
        raise InvalidGenerationError(
            "Generated response exceeds limit."
        )

    try:
        parsed = (
            GeneratedAnswer.model_validate_json(
                raw_response
            )
        )

    except ValidationError as exc:
        raise InvalidGenerationError(
            "Invalid generated response structure."
        ) from exc

    unknown_ids = (
        set(parsed.source_ids)
        - allowed_source_ids
    )

    if unknown_ids:
        raise InvalidGenerationError(
            "Generated answer cites unknown sources."
        )

    return parsed