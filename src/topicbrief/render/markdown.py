"""Markdown renderer. Source text is escaped so it stays plain text."""

from topicbrief.errors import RenderError
from topicbrief.images import valid_http_url
from topicbrief.models import Briefing, SourceDocument
from topicbrief.render.format import (
    escape_markdown,
    format_timestamp,
    paragraphs,
    single_line,
    summarizer_note,
)


def render_markdown(briefing: Briefing) -> str:
    lines: list[str] = [f"# {escape_markdown(single_line(briefing.title))}", ""]
    for paragraph in paragraphs(briefing.description):
        lines.extend((escape_markdown(paragraph), ""))
    lines.extend(
        (
            f"Generated: {format_timestamp(briefing.generated_at)}",
            "",
            (
                f"Documents: {len(briefing.documents)}. "
                f"Duplicates removed: {briefing.duplicates_removed}."
            ),
            "",
            escape_markdown(summarizer_note(briefing.summarizer)),
            "",
        )
    )
    if briefing.overview:
        lines.extend(("## Overview", ""))
        for paragraph in paragraphs(briefing.overview):
            lines.extend((escape_markdown(paragraph), ""))
    for index, document in enumerate(briefing.documents, start=1):
        lines.extend(_document_lines(index, document))
    return "\n".join(lines).rstrip() + "\n"


def _document_lines(index: int, document: SourceDocument) -> list[str]:
    lines = [f"## {index}. {escape_markdown(single_line(document.title))}", ""]
    meta = _meta(document)
    if meta:
        lines.extend((escape_markdown(meta), ""))
    if document.summary:
        for paragraph in paragraphs(document.summary):
            lines.extend((escape_markdown(paragraph), ""))
    else:
        lines.extend(("The source did not provide a summary.", ""))
    if document.image_url:
        alt = escape_markdown(single_line(document.image_alt or document.title))
        lines.extend((f"![{alt}]({_destination(document.image_url)})", ""))
    lines.extend((f"[Source]({_destination(document.url)})", ""))
    return lines


def _destination(url: str) -> str:
    safe = _require_http_url(url)
    return safe.replace("(", "%28").replace(")", "%29")


def _require_http_url(url: str) -> str:
    accepted = valid_http_url(url)
    if accepted is None:
        preview = url if len(url) <= 80 else url[:80] + "..."
        raise RenderError(f"Refusing to render a non-http URL: {preview}")
    return accepted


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
