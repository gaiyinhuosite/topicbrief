"""URL and title deduplication."""

from datetime import UTC, datetime

from topicbrief.dedupe import dedupe_documents, normalize_title, normalize_url
from topicbrief.models import SourceDocument


def _doc(identifier: str, title: str, url: str) -> SourceDocument:
    return SourceDocument(
        id=identifier,
        title=title,
        url=url,
        source_id="fixtures",
        published_at=datetime(2026, 1, 15, tzinfo=UTC),
    )


def test_normalize_url_ignores_tracking_case_port_fragment_and_slash() -> None:
    left = normalize_url("HTTPS://EXAMPLE.COM:443/fixtures/alpha/?utm_source=news#section")
    right = normalize_url("https://example.com/fixtures/alpha")
    assert left == right


def test_normalize_url_keeps_meaningful_query_and_sorts_it() -> None:
    assert normalize_url("https://example.com/a?b=1&a=2") == normalize_url(
        "https://example.com/a?a=2&b=1&utm_medium=email"
    )
    assert normalize_url("https://example.com/a?id=1") != normalize_url(
        "https://example.com/a?id=2"
    )


def test_normalize_title_casefold_and_whitespace() -> None:
    assert normalize_title("  Fixture   Document ") == normalize_title("fixture document")
    assert normalize_title("Straße") == normalize_title("STRASSE")
    assert normalize_title("   ") == ""


def test_url_or_title_keeps_first_and_reports_removals() -> None:
    documents = [
        _doc("a", "Fixture document alpha", "https://example.com/fixtures/alpha"),
        _doc("b", "Other title", "https://example.com/fixtures/alpha?utm_source=x"),
        _doc("c", "  FIXTURE   document   alpha ", "https://example.com/fixtures/mirror"),
        _doc("d", "Fixture document beta", "https://example.com/fixtures/beta"),
    ]
    result = dedupe_documents(documents, "url_or_title")
    assert [document.id for document in result.kept] == ["a", "d"]
    assert [document.id for document in result.removed] == ["b", "c"]


def test_url_strategy_does_not_collapse_titles() -> None:
    documents = [
        _doc("a", "Same", "https://example.com/one"),
        _doc("b", "Same", "https://example.com/two"),
    ]
    result = dedupe_documents(documents, "url")
    assert [document.id for document in result.kept] == ["a", "b"]


def test_title_strategy_does_not_collapse_urls() -> None:
    documents = [
        _doc("a", "One", "https://example.com/same"),
        _doc("b", "Two", "https://example.com/same/"),
    ]
    result = dedupe_documents(documents, "title")
    assert [document.id for document in result.kept] == ["a", "b"]


def test_blank_titles_are_not_duplicates() -> None:
    documents = [
        _doc("a", "   ", "https://example.com/one"),
        _doc("b", "", "https://example.com/two"),
    ]
    result = dedupe_documents(documents, "title")
    assert [document.id for document in result.kept] == ["a", "b"]


def test_empty_input() -> None:
    result = dedupe_documents((), "url_or_title")
    assert result.kept == ()
    assert result.removed == ()
