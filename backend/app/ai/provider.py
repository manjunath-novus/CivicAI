from typing import Protocol

import httpx

from backend.app.ai.config import AISettings


MAX_PROVIDER_RESPONSE_BYTES = 256 * 1024


class ProviderError(RuntimeError):
    """Language model provider request failed."""


class GenerationProvider(Protocol):

    @property
    def model_name(self) -> str:
        ...

    def generate(
        self,
        messages: list[dict[str, str]],
    ) -> str:
        ...


class OpenAICompatibleProvider:

    def __init__(
        self,
        settings: AISettings,
        transport: httpx.BaseTransport | None = None,
    ):
        self._settings = settings
        self._transport = transport

    @property
    def model_name(self) -> str:

        return self._settings.model

    def generate(
        self,
        messages: list[dict[str, str]],
    ) -> str:

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if self._settings.api_key:
            headers["Authorization"] = (
                f"Bearer {self._settings.api_key}"
            )

        payload = {
            "model": self._settings.model,
            "messages": messages,
            "response_format": {
                "type": "json_object",
            },
            "max_completion_tokens": (
                self._settings.max_completion_tokens
            ),
            "stream": False,
        }

        url = (
            self._settings.base_url.rstrip("/")
            + "/chat/completions"
        )

        try:
            with httpx.Client(
                timeout=httpx.Timeout(
                    self._settings.timeout_seconds,
                    connect=5.0,
                ),
                follow_redirects=False,
                transport=self._transport,
            ) as client:

                with client.stream(
                    "POST",
                    url,
                    headers=headers,
                    json=payload,
                ) as response:

                    response.raise_for_status()

                    raw = bytearray()

                    for chunk in response.iter_bytes():

                        raw.extend(chunk)

                        if (
                            len(raw)
                            > MAX_PROVIDER_RESPONSE_BYTES
                        ):
                            raise ProviderError(
                                "AI provider response too large."
                            )

            import json

            data = json.loads(raw)

            choice = data["choices"][0]

            if choice.get("finish_reason") != "stop":
                raise ProviderError(
                    "AI response was incomplete."
                )

            content = choice["message"]["content"]

            if (
                not isinstance(content, str)
                or not content.strip()
            ):
                raise ProviderError(
                    "AI provider returned an empty answer."
                )

            return content.strip()

        except ProviderError:
            raise

        except httpx.TimeoutException as exc:
            raise ProviderError(
                "AI provider request timed out."
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                "AI provider returned an HTTP error."
            ) from exc

        except httpx.RequestError as exc:
            raise ProviderError(
                "AI provider connection failed."
            ) from exc

        except (
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            AttributeError,
        ) as exc:
            raise ProviderError(
                "Invalid AI provider response."
            ) from exc