"""Offline pipeline using the sample topic and a temporary image fixture."""

import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from topicbrief.pipeline import run_briefing

NOW = datetime(2026, 12, 5, 9, 30, tzinfo=UTC)


def test_sample_topic_dedupes_and_writes_without_network(
    tmp_path: Path, sample_config: Path
) -> None:
    result = run_briefing(sample_config, output_dir=tmp_path, now=NOW, env={})
    briefing = result.briefing
    assert briefing.summarizer == "none"
    assert briefing.overview is None
    assert briefing.duplicates_removed == 2
    assert [document.id for document in briefing.documents] == [
        "fixture-alpha",
        "fixture-beta",
        "fixture-gamma",
    ]
    for document in briefing.documents:
        assert document.title.casefold().startswith("fixture")
        assert urlsplit(document.url).hostname == "example.com"
        assert document.image_url is None
    assert result.warnings == ()
    names = {path.name for path in result.outputs}
    assert names == {"ai-research.md", "ai-research.html", "ai-research.email.html"}
    html = (tmp_path / "ai-research.html").read_text(encoding="utf-8")
    assert "Fixture document alpha" in html
    assert "tracked link" not in html
    assert "The source did not provide a summary." in html
    assert "<img " not in html
    assert "2026-12-05 09:30 UTC" in html


def test_fixture_image_url_is_attached_and_can_be_disabled(tmp_path: Path) -> None:
    documents = {
        "documents": [
            {
                "id": "fixture-image",
                "title": "Fixture with image",
                "url": "https://example.com/fixtures/with-image",
                "summary": "Synthetic fixture that includes an image URL.",
                "image_url": "https://example.com/fixtures/with-image.png",
                "image_alt": "Fixture image",
            }
        ]
    }
    fixture = tmp_path / "documents.json"
    fixture.write_text(json.dumps(documents), encoding="utf-8")
    config = tmp_path / "topic.yaml"
    config.write_text(
        f"""
schema_version: 1
topic:
  id: with-image
  title: Image fixture
  description: Synthetic config for the image path.
sources:
  - id: fixtures
    type: fixture
    path: {fixture.name}
images:
  attach_when_present: true
render:
  formats: [html]
output:
  directory: out
""".strip()
        + "\n",
        encoding="utf-8",
    )
    result = run_briefing(config, output_dir=tmp_path / "rendered", now=NOW, env={})
    html = (tmp_path / "rendered" / "with-image.html").read_text(encoding="utf-8")
    assert result.briefing.documents[0].image_url == "https://example.com/fixtures/with-image.png"
    assert 'src="https://example.com/fixtures/with-image.png"' in html
    assert 'alt="Fixture image"' in html

    disabled = tmp_path / "disabled.yaml"
    disabled.write_text(
        config.read_text(encoding="utf-8").replace(
            "attach_when_present: true",
            "attach_when_present: false",
        ),
        encoding="utf-8",
    )
    hidden = run_briefing(disabled, output_dir=tmp_path / "hidden", now=NOW, env={})
    hidden_html = (tmp_path / "hidden" / "with-image.html").read_text(encoding="utf-8")
    assert hidden.briefing.documents[0].image_url is None
    assert "<img " not in hidden_html
