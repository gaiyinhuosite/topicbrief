"""HTTP helpers for optional live adapters.

The sample topic and the test suite do not call these functions.
"""

import json
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import cast

from topicbrief import __version__
from topicbrief.errors import HttpError

MAX_RESPONSE_BYTES = 5_000_000
USER_AGENT = f"topicbrief/{__version__} (+https://github.com/gaiyinhuosite/topicbrief)"


def fetch_bytes(url: str, *, timeout: float, user_agent: str = USER_AGENT) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/xml, application/atom+xml, application/rss+xml, */*",
        },
        method="GET",
    )
    return _open(request, timeout)


def post_json(
    url: str,
    payload: Mapping[str, object],
    *,
    headers: Mapping[str, str],
    timeout: float,
) -> dict[str, object]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = {"Content-Type": "application/json", "Accept": "application/json", **headers}
    request = urllib.request.Request(url, data=body, headers=request_headers, method="POST")
    raw = _open(request, timeout)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HttpError("Response body was not JSON") from exc
    if not isinstance(parsed, dict):
        raise HttpError("JSON response was not an object")
    return cast(dict[str, object], parsed)


def _open(request: urllib.request.Request, timeout: float) -> bytes:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return _read_limited(response)
    except urllib.error.HTTPError as exc:
        body = _error_body(exc)
        raise HttpError(f"HTTP {exc.code}", status=exc.code, body=body) from exc
    except urllib.error.URLError as exc:
        raise HttpError(f"Request failed: {exc.reason}") from exc
    except TimeoutError as exc:
        raise HttpError("Request timed out") from exc


def _read_limited(response: object) -> bytes:
    reader = getattr(response, "read", None)
    if not callable(reader):
        raise HttpError("Response body was not readable")
    data = reader(MAX_RESPONSE_BYTES + 1)
    if not isinstance(data, bytes):
        raise HttpError("Response body was not bytes")
    if len(data) > MAX_RESPONSE_BYTES:
        raise HttpError(f"Response exceeded {MAX_RESPONSE_BYTES} bytes")
    return data


def _error_body(exc: urllib.error.HTTPError) -> str:
    try:
        raw = exc.read(2048)
    except OSError:
        return ""
    return raw.decode("utf-8", errors="replace")
