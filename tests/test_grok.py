"""Optional Grok plugin. These tests inject a transport and do not call xAI."""

import json
from collections.abc import Mapping

import pytest

from topicbrief.config import TopicConfig
from topicbrief.errors import HttpError, SummarizerError
from topicbrief.models import SourceDocument
from topicbrief.summarize.grok import GrokSummarizer, extract_output_text, resolve_api_key

TOPIC = TopicConfig(
    id="ai-research",
    title="AI research news",
    description="Synthetic topic used to test the optional plugin.",
)


def _document() -> SourceDocument:
    return SourceDocument(
        id="fixture-alpha",
        title="Fixture document alpha",
        url="https://example.com/fixtures/alpha",
        source_id="fixtures",
        summary="Synthetic fixture text.",
        image_url="https://example.com/fixtures/alpha.png",
        image_alt="Fixture image",
    )


class _Capture:
    def __init__(self, response: Mapping[str, object]) -> None:
        self.response = response
        self.calls: list[dict[str, object]] = []

    def __call__(
        self,
        url: str,
        payload: Mapping[str, object],
        *,
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, object]:
        self.calls.append(
            {"url": url, "payload": dict(payload), "headers": dict(headers), "timeout": timeout}
        )
        return self.response


def _response(text: str) -> dict[str, object]:
    return {
        "output": [
            {"type": "reasoning", "summary": []},
            {
                "type": "message",
                "content": [{"type": "output_text", "text": text}],
            },
        ]
    }


def test_resolve_api_key_precedence_and_blanks() -> None:
    assert resolve_api_key({"XAI_API_KEY": "xai-key", "GROK_API_KEY": "grok-key"}) == "xai-key"
    assert resolve_api_key({"GROK_API_KEY": " grok-key "}) == "grok-key"
    with pytest.raises(SummarizerError):
        resolve_api_key({})
    with pytest.raises(SummarizerError):
        resolve_api_key({"XAI_API_KEY": "  ", "GROK_API_KEY": ""})


def test_summarizer_sends_source_fields_and_ignores_unknown_ids() -> None:
    body = json.dumps(
        {
            "overview": "Overview copied from the supplied fixture text.",
            "items": [
                {
                    "id": "fixture-alpha",
                    "summary": "Summary copied from the supplied fixture text.",
                },
                {
                    "id": "not-a-document",
                    "summary": "Ignore this item.",
                    "image_url": "https://evil.example/a.png",
                },
            ],
        }
    )
    transport = _Capture(_response(f"```json\n{body}\n```"))
    summarizer = GrokSummarizer(
        model="grok-4.7",
        timeout_seconds=30,
        env={"XAI_API_KEY": "test-key"},
        transport=transport,
    )
    overview, documents = summarizer.summarize(TOPIC, [_document()])
    assert overview == "Overview copied from the supplied fixture text."
    assert documents[0].summary == "Summary copied from the supplied fixture text."
    assert documents[0].image_url == "https://example.com/fixtures/alpha.png"
    assert len(documents) == 1
    call = transport.calls[0]
    assert call["url"] == "https://api.x.ai/v1/responses"
    payload = call["payload"]
    assert isinstance(payload, dict)
    assert payload["model"] == "grok-4.7"
    assert payload["store"] is False
    inputs = payload["input"]
    assert isinstance(inputs, list)
    user = inputs[1]
    assert isinstance(user, dict)
    content = user["content"]
    assert isinstance(content, str)
    assert "image_url" not in content
    assert "alpha.png" not in content
    headers = call["headers"]
    assert isinstance(headers, dict)
    assert headers["Authorization"] == "Bearer test-key"


def test_extracts_output_text_and_rejects_a_response_without_it() -> None:
    text = extract_output_text(_response('{"overview":"","items":[]}'))
    assert "overview" in text
    with pytest.raises(SummarizerError):
        extract_output_text({"output": [{"type": "reasoning"}]})


def test_redacts_the_api_key_from_transport_errors() -> None:
    def fail(
        url: str,
        payload: Mapping[str, object],
        *,
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, object]:
        del url, payload, headers, timeout
        raise HttpError("HTTP 401", status=401, body='{"message":"rejected test-key"}')

    summarizer = GrokSummarizer(
        model="grok-4.7",
        timeout_seconds=5,
        env={"GROK_API_KEY": "test-key"},
        transport=fail,
    )
    with pytest.raises(SummarizerError) as caught:
        summarizer.summarize(TOPIC, [_document()])
    message = str(caught.value)
    assert "test-key" not in message
    assert "[redacted]" in message


def test_invalid_model_json_raises() -> None:
    summarizer = GrokSummarizer(
        model="grok-4.7",
        timeout_seconds=5,
        env={"XAI_API_KEY": "test-key"},
        transport=_Capture(_response("not json")),
    )
    with pytest.raises(SummarizerError):
        summarizer.summarize(TOPIC, [_document()])
