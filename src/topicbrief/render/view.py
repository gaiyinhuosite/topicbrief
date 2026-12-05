"""Template context built only from briefing fields."""

from typing import TypedDict

from topicbrief import __version__
from topicbrief.errors import RenderError
from topicbrief.images import valid_http_url
from topicbrief.models import Briefing, SourceDocument
from topicbrief.render.format import (
    format_timestamp,
    iso_timestamp,
    paragraphs,
    single_line,
    summarizer_note,
)


class DocumentView(TypedDict):
    anchor: str
    title: str
    url: str
    meta: str
    summary_paragraphs: list[str]
    missing_summary: bool
    image_url: str | None
    image_alt: str


class BriefingView(TypedDict):
    title: str
    language: str
    description_paragraphs: list[str]
    generated_at: str
    generated_at_iso: str
    document_count: int
    duplicates_removed: int
    note: str
    overview_paragraphs: list[str]
    documents: list[DocumentView]
    version: str


def briefing_view(briefing: Briefing) -> BriefingView:
    return {
        "title": briefing.title,
        "language": briefing.language,
        "description_paragraphs": paragraphs(briefing.description),
        "generated_at": format_timestamp(briefing.generated_at),
        "generated_at_iso": iso_timestamp(briefing.generated_at),
        "document_count": len(briefing.documents),
        "duplicates_removed": briefing.duplicates_removed,
        "note": summarizer_note(briefing.summarizer),
        "overview_paragraphs": paragraphs(briefing.overview) if briefing.overview else [],
        "documents": [
            _document_view(document, index)
            for index, document in enumerate(briefing.documents, start=1)
        ],
        "version": __version__,
    }


def _document_view(document: SourceDocument, index: int) -> DocumentView:
    return {
        "anchor": f"item-{index}",
        "title": document.title,
        "url": _require_http_url(document.url),
        "meta": _meta(document),
        "summary_paragraphs": paragraphs(document.summary) if document.summary else [],
        "missing_summary": document.summary is None,
        "image_url": _optional_http_url(document.image_url),
        "image_alt": document.image_alt or document.title,
    }


def _require_http_url(url: str) -> str:
    accepted = valid_http_url(url)
    if accepted is None:
        preview = url if len(url) <= 80 else url[:80] + "..."
        raise RenderError(f"Refusing to render a non-http URL: {preview}")
    return accepted


def _optional_http_url(url: str | None) -> str | None:
    if url is None:
        return None
    return _require_http_url(url)


def _meta(document: SourceDocument) -> str:
    parts: list[str] = []
    if document.published_at is not None:
        parts.append(format_timestamp(document.published_at))
    if document.authors:
        parts.append(", ".join(single_line(author) for author in document.authors))
    if document.source_id:
        parts.append(document.source_id)
    if document.tags:
        parts.append(", ".join(single_line(tag) for tag in document.tags))
    return " · ".join(parts)
