"""Documents and the briefing passed to the renderers."""

from dataclasses import dataclass
from dataclasses import replace as replace_document
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class SourceDocument:
    """One source item.

    Fields are copied from the source. The Grok plugin may replace ``summary``.
    Nothing else is filled in after gather.
    """

    id: str
    title: str
    url: str
    source_id: str
    published_at: datetime | None = None
    summary: str | None = None
    authors: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    image_url: str | None = None
    image_alt: str | None = None

    def replace(self, **changes: Any) -> "SourceDocument":
        return replace_document(self, **changes)


@dataclass(frozen=True, slots=True)
class Briefing:
    """Rendered view of one topic after gather, dedupe, and the optional summarizer."""

    topic_id: str
    title: str
    description: str
    language: str
    generated_at: datetime
    documents: tuple[SourceDocument, ...]
    overview: str | None
    duplicates_removed: int
    summarizer: str
