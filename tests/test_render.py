"""Markdown, HTML, and email rendering."""

from datetime import UTC, datetime

import pytest

from topicbrief.errors import RenderError
from topicbrief.models import Briefing, SourceDocument
from topicbrief.render.html import render_email, render_html
from topicbrief.render.markdown import render_markdown

NOW = datetime(2026, 12, 5, 9, 30, tzinfo=UTC)


def _briefing(
    *documents: SourceDocument, overview: str | None = None, summarizer: str = "none"
) -> Briefing:
    return Briefing(
        topic_id="ai-research",
        title="AI research news",
        description="Synthetic description for the renderer test.",
        language="en",
        generated_at=NOW,
        documents=documents,
        overview=overview,
        duplicates_removed=2,
        summarizer=summarizer,
    )


def _alpha() -> SourceDocument:
    return SourceDocument(
        id="fixture-alpha",
        title="Fixture <script>alert(1)</script>",
        url="https://example.com/fixtures/alpha?b=1&c=2",
        source_id="sample-fixtures",
        published_at=datetime(2026, 1, 15, 12, 0, tzinfo=UTC),
        summary="Synthetic text with *stars* and a <b>tag</b>.",
        authors=("Fixture Author",),
        tags=("fixture",),
    )


def _image() -> SourceDocument:
    return SourceDocument(
        id="fixture-image",
        title="Fixture with image",
        url="https://example.com/fixtures/with-image",
        source_id="sample-fixtures",
        summary="Synthetic fixture that includes an image URL on example.com.",
        image_url="https://example.com/fixtures/with-image.png",
        image_alt="Fixture image",
    )


def _gamma() -> SourceDocument:
    return SourceDocument(
        id="fixture-gamma",
        title="Fixture document gamma",
        url="https://example.com/fixtures/gamma",
        source_id="sample-fixtures",
    )


def test_markdown_escapes_source_text_and_attaches_only_supplied_images() -> None:
    text = render_markdown(
        _briefing(_alpha(), _image(), _gamma(), overview="Overview from the test.")
    )
    assert text.startswith("# AI research news\n")
    assert "2026-12-05 09:30 UTC" in text
    assert "Duplicates removed: 2." in text
    assert "did not generate a summary" in text
    assert "## Overview" in text
    assert "Overview from the test." in text
    assert "<script>" not in text
    assert "&lt;script&gt;" in text
    assert "\\*stars\\*" in text
    assert "![Fixture image](https://example.com/fixtures/with-image.png)" in text
    assert text.count("![") == 1
    assert "The source did not provide a summary." in text
    assert "[Source](https://example.com/fixtures/gamma)" in text


def test_html_is_self_contained_and_escapes_text() -> None:
    html = render_html(_briefing(_alpha(), _image(), _gamma()))
    assert html.startswith("<!DOCTYPE html>")
    assert "<style>" in html
    assert 'rel="stylesheet"' not in html
    assert "<article" in html
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert 'src="https://example.com/fixtures/with-image.png"' in html
    assert 'href="https://example.com/fixtures/alpha?b=1&amp;c=2"' in html
    assert "The source did not provide a summary." in html
    assert 'datetime="2026-12-05T09:30:00+00:00"' in html
    assert "## Overview" not in html
    assert "<h2>Overview</h2>" not in html


def test_email_uses_inline_styles_and_the_same_image_rule() -> None:
    email = render_email(_briefing(_image(), _gamma(), overview="Short overview."))
    assert 'role="presentation"' in email
    assert 'width="600"' in email
    assert "<style" not in email
    assert 'rel="stylesheet"' not in email
    assert "<article" not in email
    assert 'src="https://example.com/fixtures/with-image.png"' in email
    assert email.count("<img ") == 1
    assert "The source did not provide a summary." in email
    assert "Short overview." in email
    assert "optional grok plugin" not in email


def test_grok_note_is_labeled_as_optional_plugin_output() -> None:
    email = render_email(_briefing(_gamma(), summarizer="grok"))
    assert "optional grok plugin" in email


def test_renderer_refuses_a_non_http_url() -> None:
    document = SourceDocument(
        id="bad",
        title="Fixture",
        url="javascript:alert(1)",
        source_id="fixtures",
    )
    with pytest.raises(RenderError):
        render_html(_briefing(document))
    with pytest.raises(RenderError):
        render_markdown(_briefing(document))
