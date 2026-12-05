"""RSS and Atom URL adapter. `gather` is the only method that fetches."""

from topicbrief import http
from topicbrief.config import RssSourceConfig
from topicbrief.errors import HttpError, SourceError
from topicbrief.sources.base import GatherResult
from topicbrief.sources.feed import parse_feed


class RssSource:
    def __init__(self, config: RssSourceConfig) -> None:
        self._config = config

    def gather(self) -> GatherResult:
        try:
            payload = http.fetch_bytes(self._config.url, timeout=self._config.timeout_seconds)
        except HttpError as exc:
            raise SourceError(f"{self._config.id}: {exc}") from exc
        parsed = parse_feed(payload, source_id=self._config.id, max_items=self._config.max_items)
        warnings: tuple[str, ...] = ()
        if parsed.skipped:
            warnings = (
                f"{self._config.id}: skipped {parsed.skipped} items "
                "with no title or no http(s) link",
            )
        return GatherResult(parsed.documents, warnings)
