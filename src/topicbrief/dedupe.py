"""Deterministic URL and title deduplication.

Normalization is exact, not fuzzy: host case, default ports, fragments,
trailing slashes, tracking parameters, and query order. Titles are casefolded
with whitespace collapsed. Blank titles never match each other.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit, urlunsplit

from topicbrief.models import SourceDocument

TrackingKey = str

_TRACKING_KEYS = frozenset(
    {
        "fbclid",
        "gclid",
        "igshid",
        "mc_cid",
        "mc_eid",
        "ref_src",
        "yclid",
    }
)


@dataclass(frozen=True, slots=True)
class DedupeResult:
    kept: tuple[SourceDocument, ...]
    removed: tuple[SourceDocument, ...]


def normalize_title(title: str) -> str:
    """Return a comparison key. An empty result means 'do not match on title'."""
    return " ".join(title.casefold().split())


def normalize_url(url: str) -> str:
    """Return a comparison key for an http(s) URL, or a collapsed fallback."""
    stripped = url.strip()
    parts = urlsplit(stripped)
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        return " ".join(stripped.split()).casefold()
    scheme = parts.scheme.lower()
    netloc = _netloc(scheme, parts)
    path = parts.path.rstrip("/")
    query = _query(parts.query)
    return urlunsplit((scheme, netloc, path, query, ""))


def dedupe_documents(documents: Sequence[SourceDocument], strategy: str) -> DedupeResult:
    """Keep the first document in source order. Later URL or title matches drop."""
    if strategy not in {"url", "title", "url_or_title"}:
        message = f"Unknown dedupe strategy: {strategy}"
        raise ValueError(message)
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    kept: list[SourceDocument] = []
    removed: list[SourceDocument] = []
    for document in documents:
        url_key = normalize_url(document.url)
        title_key = normalize_title(document.title)
        url_match = url_key in seen_urls
        title_match = bool(title_key) and title_key in seen_titles
        if strategy == "url":
            drop = url_match
        elif strategy == "title":
            drop = title_match
        else:
            drop = url_match or title_match
        if drop:
            removed.append(document)
            continue
        seen_urls.add(url_key)
        if title_key:
            seen_titles.add(title_key)
        kept.append(document)
    return DedupeResult(tuple(kept), tuple(removed))


def _netloc(scheme: str, parts: SplitResult) -> str:
    """Compare host and non-default port. Userinfo is ignored."""
    host = (parts.hostname or "").lower()
    if ":" in host:
        host = f"[{host}]"
    port = parts.port
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        return f"{host}:{port}"
    return host


def _query(query: str) -> str:
    pairs = []
    for key, value in parse_qsl(query, keep_blank_values=True):
        lowered = key.casefold()
        if lowered.startswith("utm_") or lowered in _TRACKING_KEYS:
            continue
        pairs.append((key, value))
    pairs.sort()
    return urlencode(pairs)
