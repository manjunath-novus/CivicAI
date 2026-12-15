from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)


class KnowledgeSearchRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    query: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=1000,
        ),
    ]

    top_k: int = Field(
        default=3,
        ge=1,
        le=10,
    )


class KnowledgeSource(BaseModel):

    chunk_id: str
    source: str
    title: str
    section: str
    text: str

    score: float = Field(
        ge=-1,
        le=1,
    )


class KnowledgeSearchResponse(BaseModel):

    query: str
    model_name: str
    results: list[KnowledgeSource]
    sufficient_context: bool
    message: str