"""arXiv API adapter. The query URL is pure; `gather` is the only method that fetches.

API: https://export.arxiv.org/api/query
"""

from urllib.parse import urlencode

from topicbrief import http
from topicbrief.config import ArxivSourceConfig
from topicbrief.errors import HttpError, SourceError
from topicbrief.sources.base import GatherResult
from topicbrief.sources.feed import parse_feed

ARXIV_API_URL = "https://export.arxiv.org/api/query"


def arxiv_query_url(config: ArxivSourceConfig) -> str:
    """Build the public arXiv query URL. This does not perform a request."""
    params = {
        "search_query": config.query,
        "start": "0",
        "max_results": str(config.max_results),
        "sortBy": config.sort_by,
        "sortOrder": config.sort_order,
    }
    return f"{ARXIV_API_URL}?{urlencode(params)}"


class ArxivSource:
    def __init__(self, config: ArxivSourceConfig) -> None:
        self._config = config

    def gather(self) -> GatherResult:
        url = arxiv_query_url(self._config)
        try:
            payload = http.fetch_bytes(url, timeout=self._config.timeout_seconds)
        except HttpError as exc:
            raise SourceError(f"{self._config.id}: {exc}") from exc
        parsed = parse_feed(payload, source_id=self._config.id, max_items=self._config.max_results)
        warnings: tuple[str, ...] = ()
        if parsed.skipped:
            warnings = (
                f"{self._config.id}: skipped {parsed.skipped} entries "
                "with no title or no http(s) link",
            )
        return GatherResult(parsed.documents, warnings)
