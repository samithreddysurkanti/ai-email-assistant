"""Tests for our OpenAI code. A fake SDK is used, so no real request is made."""

from types import SimpleNamespace

import httpx
import openai
import pytest

from email_assistant.ai_client import AIServiceError, DemoClient, OpenAIClient, create_ai_client
from email_assistant.validation import validate_response
from tests.helpers import SAMPLE_EMAIL, ai_json


class FakeSDK:
    def __init__(self, outcome):
        self.outcome = outcome
        self.request = None
        self.responses = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.request = request
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def make_response(text="", part_type="output_text", status="completed"):
    message = SimpleNamespace(type="message", content=[SimpleNamespace(type=part_type)])
    return SimpleNamespace(output=[message], output_text=text, status=status)


def make_client(outcome, **options):
    sdk = FakeSDK(outcome)
    return OpenAIClient("test-key", "test-model", "Test Team", sdk_client=sdk, **options), sdk


def status_error(error_class, code):
    response = httpx.Response(code, request=httpx.Request("POST", "https://example.com"))
    return error_class("secret internal text", response=response, body=None)


def test_request_uses_strict_schema_and_returns_text():
    client, sdk = make_client(make_response(ai_json()), reasoning_effort="low")
    assert client.generate(SAMPLE_EMAIL) == ai_json()
    assert sdk.request["text"]["format"]["strict"] is True
    assert sdk.request["store"] is False
    assert sdk.request["reasoning"] == {"effort": "low"}
    assert SAMPLE_EMAIL in sdk.request["input"]
    assert "Test Team" in sdk.request["instructions"]


def test_blank_reasoning_effort_is_not_sent():
    client, sdk = make_client(make_response(ai_json()))
    client.generate(SAMPLE_EMAIL)
    assert "reasoning" not in sdk.request


def test_refusal_becomes_a_clear_error():
    client, _ = make_client(make_response(part_type="refusal"))
    with pytest.raises(AIServiceError, match="declined"):
        client.generate(SAMPLE_EMAIL)


@pytest.mark.parametrize(
    "error, expected",
    [
        (status_error(openai.AuthenticationError, 401), "API key"),
        (status_error(openai.RateLimitError, 429), "rate limit"),
        (status_error(openai.NotFoundError, 404), "OPENAI_MODEL"),
        (status_error(openai.BadRequestError, 400), "settings"),
        (status_error(openai.InternalServerError, 500), "try again"),
        (openai.APITimeoutError(httpx.Request("POST", "https://example.com")), "too long"),
        (openai.APIConnectionError(request=httpx.Request("POST", "https://example.com")), "connect"),
    ],
)
def test_api_errors_become_friendly_messages(error, expected):
    client, _ = make_client(error)
    with pytest.raises(AIServiceError, match=expected) as caught:
        client.generate(SAMPLE_EMAIL)
    assert "secret internal text" not in str(caught.value)


def test_missing_key_is_explained():
    with pytest.raises(AIServiceError, match="OPENAI_API_KEY"):
        OpenAIClient("", "test-model", "Test Team").generate(SAMPLE_EMAIL)


@pytest.mark.parametrize(
    "text, category",
    [
        ("I would love to join!", "interested"),
        ("Sorry, I am not interested.", "not_interested"),
        ("What is your budget?", "pricing_inquiry"),
        ("Let's work together on my new podcast.", "collaboration_request"),
        ("Where is your office?", "general_inquiry"),
    ],
)
def test_demo_mode_returns_valid_data(text, category):
    data, issues = validate_response(DemoClient("Test Team").generate(text))
    assert data["category"] == category
    assert issues == []


def test_unknown_mode_is_rejected():
    with pytest.raises(ValueError, match="AI_MODE"):
        create_ai_client({"AI_MODE": "magic"})
