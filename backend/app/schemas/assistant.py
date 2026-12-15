from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
)

from backend.app.schemas.knowledge import (
    KnowledgeSource,
)


AssistantMode = Literal[
    "generated",
    "retrieval_only",
    "insufficient_context",
]


AssistantReason = Literal[
    "llm_disabled",
    "provider_unavailable",
    "invalid_generation",
    "no_relevant_context",
    "model_abstained",
]


class AssistantAskRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
    )

    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=3,
            max_length=1000,
        ),
    ]


class AssistantAskResponse(BaseModel):

    question: str

    answer: str

    mode: AssistantMode

    reason: AssistantReason | None = None

    model_name: str | None = None

    sources: list[KnowledgeSource]

    disclaimer: str = (
        "CivicAI is a simulated municipal grievance "
        "management system, not an official government "
        "information or emergency response service."
    )