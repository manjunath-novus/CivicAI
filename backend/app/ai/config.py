from dataclasses import dataclass, field
from functools import lru_cache
import os
from urllib.parse import urlsplit

from dotenv import dotenv_values


@dataclass(frozen=True)
class AISettings:

    enabled: bool = False

    base_url: str = (
        "https://api.openai.com/v1"
    )

    api_key: str = field(
        default="",
        repr=False,
    )

    model: str = ""

    timeout_seconds: float = 20.0

    max_completion_tokens: int = 800

    retrieval_top_k: int = 3

    retrieval_min_score: float = 0.35

    def __post_init__(self):

        if not 1 <= self.timeout_seconds <= 60:
            raise ValueError(
                "AI timeout must be between 1 and 60 seconds."
            )

        if not 100 <= self.max_completion_tokens <= 2000:
            raise ValueError(
                "Invalid AI completion token limit."
            )

        if not 1 <= self.retrieval_top_k <= 5:
            raise ValueError(
                "Invalid AI retrieval result limit."
            )

        if not 0 <= self.retrieval_min_score <= 1:
            raise ValueError(
                "Invalid retrieval similarity threshold."
            )

        if not self.enabled:
            return

        if not self.model.strip():
            raise ValueError(
                "An AI model must be configured."
            )

        url = urlsplit(self.base_url)

        local_hosts = {
            "localhost",
            "127.0.0.1",
            "::1",
        }

        if (
            not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError(
                "Invalid AI provider URL."
            )

        if url.scheme != "https":
            if (
                url.scheme != "http"
                or url.hostname not in local_hosts
            ):
                raise ValueError(
                    "AI provider must use HTTPS "
                    "unless running locally."
                )

        if (
            url.hostname not in local_hosts
            and not self.api_key.strip()
        ):
            raise ValueError(
                "Remote AI provider requires an API key."
            )


@lru_cache(maxsize=1)
def get_ai_settings() -> AISettings:

    file_values = dotenv_values(".env")

    def read(name: str, default: str) -> str:
        return os.getenv(
            name,
            file_values.get(name) or default,
        )

    enabled_value = read(
        "CIVICAI_AI_ENABLED",
        "false",
    ).strip().lower()

    if enabled_value not in {
        "true", "false", "1", "0",
    }:
        raise ValueError(
            "Invalid CIVICAI_AI_ENABLED value."
        )

    return AISettings(
        enabled=enabled_value in {"true", "1"},

        base_url=read(
            "CIVICAI_AI_BASE_URL",
            "https://api.openai.com/v1",
        ).rstrip("/"),

        api_key=read(
            "CIVICAI_AI_API_KEY",
            "",
        ).strip(),

        model=read(
            "CIVICAI_AI_MODEL",
            "",
        ).strip(),

        timeout_seconds=float(
            read(
                "CIVICAI_AI_TIMEOUT",
                "20",
            )
        ),

        max_completion_tokens=int(
            read(
                "CIVICAI_AI_MAX_TOKENS",
                "800",
            )
        ),

        retrieval_top_k=int(
            read(
                "CIVICAI_AI_TOP_K",
                "3",
            )
        ),

        retrieval_min_score=float(
            read(
                "CIVICAI_AI_MIN_SCORE",
                "0.35",
            )
        ),
    )