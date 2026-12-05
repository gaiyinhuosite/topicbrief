"""Optional Grok/xAI summarizer plugin.

Used only when a topic config sets `summarize.provider` to `grok`.
The API key is read from `XAI_API_KEY` or `GROK_API_KEY`. It is never read
from the topic file. Requests use the Responses API and set `store` to false.

Docs: https://docs.x.ai/developers/model-capabilities/text/generate-text
"""

import json
from collections.abc import Mapping, Sequence
from typing import Protocol

from topicbrief import http
from topicbrief.config import TopicConfig
from topicbrief.errors import HttpError, SummarizerError
from topicbrief.models import SourceDocument

_DEFAULT_API_ROOT = "https://api.x.ai/v1"
_MAX_OVERVIEW_CHARS = 4000
_MAX_ITEM_CHARS = 4000

_SYSTEM_PROMPT = """You summarize source documents for a topic briefing.
Use only the title, URL, summary, authors, and published time in the user message.
Do not add facts, names, quotations, or image URLs that are not in the input.
Do not claim that an image exists.
If a document's summary is null, set that item's summary to "The source did not provide a summary."
Write the overview only from the supplied text. If there is not enough text, use an empty string.
Keep the overview under 120 words and each item summary under 80 words.
Return a JSON object and nothing else, with this shape:
{"overview":"string","items":[{"id":"string","summary":"string"}]}
Every item id must be copied from the input. Do not add items."""


class JsonTransport(Protocol):
    def __call__(
        self,
        url: str,
        payload: Mapping[str, object],
        *,
        headers: Mapping[str, str],
        timeout: float,
    ) -> Mapping[str, object]:
        """POST JSON and return the decoded object."""


class GrokSummarizer:
    def __init__(
        self,
        *,
        model: str,
        timeout_seconds: float,
        env: Mapping[str, str],
        transport: JsonTransport | None = None,
    ) -> None:
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.api_key = resolve_api_key(env)
        self.api_root = (env.get("XAI_API_BASE") or _DEFAULT_API_ROOT).rstrip("/")
        self._transport = transport or _default_transport

    def summarize(
        self,
        topic: TopicConfig,
        documents: Sequence[SourceDocument],
    ) -> tuple[str | None, tuple[SourceDocument, ...]]:
        user_content = json.dumps(_user_payload(topic, documents), ensure_ascii=False)
        payload: dict[str, object] = {
            "model": self.model,
            "store": False,
            "max_output_tokens": 4096,
            "input": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": http.USER_AGENT,
        }
        try:
            response = self._transport(
                f"{self.api_root}/responses",
                payload,
                headers=headers,
                timeout=self.timeout_seconds,
            )
        except HttpError as exc:
            detail = _public_error(exc.body, self.api_key) or str(exc)
            raise SummarizerError(f"Grok request failed: {_redact(detail, self.api_key)}") from exc
        except SummarizerError:
            raise
        except Exception as exc:
            raise SummarizerError(
                f"Grok request failed: {_redact(str(exc), self.api_key)}"
            ) from exc
        if response.get("error"):
            message = _public_error(json.dumps(response.get("error")), self.api_key)
            raise SummarizerError(f"Grok request failed: {message or 'unknown error'}")
        overview, summaries = _parse_briefing_json(extract_output_text(response))
        return overview, _apply_summaries(documents, summaries)


def resolve_api_key(env: Mapping[str, str]) -> str:
    """Prefer `XAI_API_KEY`. Fall back to `GROK_API_KEY`. Refuse blank values."""
    for name in ("XAI_API_KEY", "GROK_API_KEY"):
        value = env.get(name)
        if value and value.strip():
            return value.strip()
    raise SummarizerError(
        "summarize.provider is grok, but neither XAI_API_KEY nor GROK_API_KEY is set. "
        "Export one of them, or set summarize.provider to none."
    )


def extract_output_text(payload: Mapping[str, object]) -> str:
    """Read assistant text from a Responses API body. Reasoning items are ignored."""
    output = payload.get("output")
    if not isinstance(output, list):
        raise SummarizerError("Grok response did not include output text")
    chunks: list[str] = []
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            chunks.append(content)
            continue
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") not in {"output_text", "text"}:
                continue
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                chunks.append(text)
    if not chunks:
        raise SummarizerError("Grok response did not include output text")
    return "\n".join(chunks)


def _default_transport(
    url: str,
    payload: Mapping[str, object],
    *,
    headers: Mapping[str, str],
    timeout: float,
) -> Mapping[str, object]:
    return http.post_json(url, payload, headers=headers, timeout=timeout)


def _user_payload(topic: TopicConfig, documents: Sequence[SourceDocument]) -> dict[str, object]:
    return {
        "topic": {
            "id": topic.id,
            "title": topic.title,
            "description": topic.description,
            "language": topic.language,
        },
        "documents": [
            {
                "id": document.id,
                "title": document.title,
                "url": document.url,
                "published_at": (
                    document.published_at.isoformat() if document.published_at is not None else None
                ),
                "summary": document.summary,
                "authors": list(document.authors),
            }
            for document in documents
        ],
    }


def _parse_briefing_json(text: str) -> tuple[str | None, dict[str, str]]:
    data = _load_json_object(text)
    if "overview" not in data or "items" not in data:
        raise SummarizerError("Grok JSON must include overview and items")
    overview = _overview(data["overview"])
    items = data["items"]
    if not isinstance(items, list):
        raise SummarizerError("Grok JSON items must be a list")
    summaries: dict[str, str] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        identifier = item.get("id")
        summary = item.get("summary")
        if not isinstance(identifier, str) or not isinstance(summary, str):
            continue
        text_value = summary.strip()
        if not text_value:
            continue
        if len(text_value) > _MAX_ITEM_CHARS:
            raise SummarizerError("Grok item summary exceeded the length limit")
        summaries[identifier] = text_value
    return overview, summaries


def _overview(value: object) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise SummarizerError("Grok JSON overview must be a string")
    text = value.strip()
    if not text:
        return None
    if len(text) > _MAX_OVERVIEW_CHARS:
        raise SummarizerError("Grok overview exceeded the length limit")
    return text


def _load_json_object(text: str) -> dict[str, object]:
    candidate = _strip_fence(text)
    try:
        value = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end <= start:
            raise SummarizerError("Grok response was not JSON") from None
        try:
            value = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError as exc:
            raise SummarizerError("Grok response was not JSON") from exc
    if not isinstance(value, dict):
        raise SummarizerError("Grok response JSON must be an object")
    return value


def _strip_fence(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped
    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _apply_summaries(
    documents: Sequence[SourceDocument],
    summaries: Mapping[str, str],
) -> tuple[SourceDocument, ...]:
    updated: list[SourceDocument] = []
    for document in documents:
        summary = summaries.get(document.id)
        if summary is None:
            updated.append(document)
        else:
            updated.append(document.replace(summary=summary))
    return tuple(updated)


def _public_error(body: str, api_key: str) -> str:
    text = body.strip()
    if not text:
        return ""
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return _limit(_redact(text, api_key))
    if isinstance(parsed, dict):
        message = parsed.get("message")
        if isinstance(message, str):
            return _limit(_redact(message, api_key))
    return _limit(_redact(text, api_key))


def _redact(text: str, api_key: str) -> str:
    if not api_key:
        return text
    return text.replace(api_key, "[redacted]")


def _limit(text: str) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= 300:
        return collapsed
    return collapsed[:300] + "..."
