import json

import httpx
import pytest

from backend.app.ai.config import AISettings

from backend.app.ai.provider import (
    OpenAICompatibleProvider,
    ProviderError,
)


@pytest.fixture
def settings():

    return AISettings(
        enabled=True,
        base_url="https://example.com/v1",
        api_key="test-key",
        model="test-model",
    )


MESSAGES = [
    {
        "role": "system",
        "content": "Return JSON.",
    },
    {
        "role": "user",
        "content": "Test question",
    },
]


def test_ai_disabled_by_default():

    assert AISettings().enabled is False


def test_enabled_ai_requires_model():

    with pytest.raises(ValueError):
        AISettings(
            enabled=True,
            api_key="test-key",
        )


def test_remote_provider_requires_https():

    with pytest.raises(ValueError):
        AISettings(
            enabled=True,
            model="test-model",
            api_key="test-key",
            base_url="http://example.com/v1",
        )


def test_remote_provider_requires_api_key():

    with pytest.raises(ValueError):
        AISettings(
            enabled=True,
            model="test-model",
        )


def test_allows_local_provider_without_key():

    settings = AISettings(
        enabled=True,
        model="local-model",
        base_url="http://localhost:11434/v1",
    )

    assert settings.enabled is True


def test_api_key_hidden_from_representation(
    settings,
):

    assert "test-key" not in repr(settings)


def test_provider_generates_answer(settings):

    def handler(request):

        assert request.method == "POST"

        assert str(request.url) == (
            "https://example.com/v1/chat/completions"
        )

        assert request.headers["Authorization"] == (
            "Bearer test-key"
        )

        payload = json.loads(request.content)

        assert payload["model"] == "test-model"

        assert payload["messages"] == MESSAGES

        assert payload["response_format"] == {
            "type": "json_object",
        }

        assert payload["stream"] is False

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": '{"answer":"Test"}',
                        },
                    }
                ]
            },
        )

    provider = OpenAICompatibleProvider(
        settings,
        transport=httpx.MockTransport(handler),
    )

    assert provider.generate(MESSAGES) == (
        '{"answer":"Test"}'
    )


def test_provider_handles_timeout(settings):

    def handler(request):

        raise httpx.ReadTimeout(
            "Test timeout",
            request=request,
        )

    provider = OpenAICompatibleProvider(
        settings,
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(
        ProviderError,
        match="timed out",
    ):
        provider.generate(MESSAGES)


@pytest.mark.parametrize(
    "status_code",
    [401, 429, 500],
)
def test_provider_handles_http_errors(
    settings,
    status_code,
):

    def handler(request):

        return httpx.Response(
            status_code,
            json={"error": "Test failure"},
        )

    provider = OpenAICompatibleProvider(
        settings,
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(
        ProviderError,
        match="HTTP error",
    ):
        provider.generate(MESSAGES)


def test_provider_rejects_malformed_response(
    settings,
):

    def handler(request):

        return httpx.Response(
            200,
            json={"unexpected": "response"},
        )

    provider = OpenAICompatibleProvider(
        settings,
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(ProviderError):
        provider.generate(MESSAGES)


def test_provider_rejects_truncated_generation(
    settings,
):

    def handler(request):

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {
                            "content": '{"answer":',
                        },
                    }
                ]
            },
        )

    provider = OpenAICompatibleProvider(
        settings,
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(
        ProviderError,
        match="incomplete",
    ):
        provider.generate(MESSAGES)