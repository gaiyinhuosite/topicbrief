"""RSS and Atom parsing, plus adapter wiring that does not open a socket."""

from pathlib import Path

import pytest

from topicbrief.config import ArxivSourceConfig, RssSourceConfig
from topicbrief.errors import SourceError
from topicbrief.sources.arxiv import ArxivSource, arxiv_query_url
from topicbrief.sources.feed import parse_feed
from topicbrief.sources.rss import RssSource

DATA = Path(__file__).resolve().parent / "data"


def test_rss_parser_keeps_only_real_image_urls_and_skips_incomplete_items() -> None:
    parsed = parse_feed((DATA / "rss.xml").read_bytes(), source_id="feed", max_items=20)
    assert parsed.skipped == 2
    by_url = {document.url: document for document in parsed.documents}
    assert set(by_url) == {
        "https://example.com/fixtures/rss-1",
        "https://example.com/fixtures/rss-2",
        "https://example.com/fixtures/rss-3",
        "https://example.com/fixtures/rss-5",
    }
    image = by_url["https://example.com/fixtures/rss-1"]
    assert image.id == "fixture-rss-1"
    assert image.image_url == "https://example.com/fixtures/rss-1.png"
    assert image.authors == ("Fixture Author",)
    assert image.published_at is not None
    assert image.published_at.year == 2026
    audio = by_url["https://example.com/fixtures/rss-2"]
    assert audio.image_url is None
    thumbnail = by_url["https://example.com/fixtures/rss-3"]
    assert thumbnail.image_url == "https://example.com/fixtures/rss-3.jpg"
    assert thumbnail.summary == "Synthetic HTML description."
    relative = by_url["https://example.com/fixtures/rss-5"]
    assert relative.image_url is None


def test_atom_parser_prefers_html_link_and_does_not_invent_an_image() -> None:
    parsed = parse_feed((DATA / "atom.xml").read_bytes(), source_id="arxiv", max_items=20)
    assert parsed.skipped == 0
    first, second = parsed.documents
    assert first.url == "https://example.com/fixtures/atom-1"
    assert "atom-1.pdf" not in first.url
    assert first.summary == "Synthetic atom fixture. Not a real article."
    assert first.authors == ("Fixture Author",)
    assert first.image_url is None
    assert second.title == "Fixture atom spaces"
    assert second.summary is None
    assert second.image_url is None


def test_max_items_slices_after_skips() -> None:
    parsed = parse_feed((DATA / "rss.xml").read_bytes(), source_id="feed", max_items=1)
    assert len(parsed.documents) == 1
    assert parsed.documents[0].url == "https://example.com/fixtures/rss-1"


def test_invalid_xml_and_unknown_root() -> None:
    with pytest.raises(SourceError):
        parse_feed(b"<rss>", source_id="feed", max_items=5)
    with pytest.raises(SourceError):
        parse_feed(b"<html></html>", source_id="feed", max_items=5)


def test_arxiv_query_url_is_pure() -> None:
    config = ArxivSourceConfig.model_validate(
        {"id": "arxiv", "type": "arxiv", "query": "cat:cs.AI", "max_results": 10}
    )
    url = arxiv_query_url(config)
    assert url.startswith("https://export.arxiv.org/api/query?")
    assert "search_query=cat%3Acs.AI" in url
    assert "max_results=10" in url
    assert "sortBy=submittedDate" in url


def test_rss_and_arxiv_gather_use_the_http_helper(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    rss_body = (DATA / "rss.xml").read_bytes()
    atom_body = (DATA / "atom.xml").read_bytes()

    def fake_fetch(url: str, *, timeout: float, user_agent: str = "") -> bytes:
        del timeout, user_agent
        calls.append(url)
        if "export.arxiv.org" in url:
            return atom_body
        return rss_body

    monkeypatch.setattr("topicbrief.http.fetch_bytes", fake_fetch)
    rss_config = RssSourceConfig.model_validate(
        {"id": "feed", "type": "rss", "url": "https://example.com/fixtures/feed.xml"}
    )
    rss_result = RssSource(rss_config).gather()
    assert rss_result.documents
    assert rss_result.warnings
    assert "skipped 2" in rss_result.warnings[0]

    arxiv_config = ArxivSourceConfig.model_validate(
        {"id": "arxiv", "type": "arxiv", "query": "cat:cs.AI"}
    )
    arxiv_result = ArxivSource(arxiv_config).gather()
    assert arxiv_result.documents[0].image_url is None
    assert calls[0] == "https://example.com/fixtures/feed.xml"
    assert calls[1].startswith("https://export.arxiv.org/api/query?")
