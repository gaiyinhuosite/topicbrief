"""Image URLs are kept only when the source already provided an absolute http(s) URL."""

from topicbrief.images import apply_image_policy
from topicbrief.models import SourceDocument


def _doc(image_url: str | None, image_alt: str | None = None) -> SourceDocument:
    return SourceDocument(
        id="fixture-image",
        title="Fixture with image",
        url="https://example.com/fixtures/item",
        source_id="fixtures",
        image_url=image_url,
        image_alt=image_alt,
    )


def test_keeps_absolute_https_url_and_uses_title_as_alt() -> None:
    result = apply_image_policy(
        [_doc("https://example.com/fixtures/item.png")],
        attach_when_present=True,
    )
    document = result.documents[0]
    assert document.image_url == "https://example.com/fixtures/item.png"
    assert document.image_alt == "Fixture with image"
    assert result.warnings == ()


def test_keeps_supplied_alt_text() -> None:
    result = apply_image_policy(
        [_doc("https://example.com/fixtures/item.png", "Fixture image")],
        attach_when_present=True,
    )
    assert result.documents[0].image_alt == "Fixture image"


def test_drops_non_http_urls_without_inventing_a_replacement() -> None:
    for image_url in ("javascript:alert(1)", "data:image/png;base64,aaaa", "/local.png", "   "):
        result = apply_image_policy([_doc(image_url)], attach_when_present=True)
        assert result.documents[0].image_url is None
        assert result.documents[0].image_alt is None
        assert "example.com" not in "".join(result.warnings)


def test_missing_image_stays_missing() -> None:
    result = apply_image_policy([_doc(None)], attach_when_present=True)
    assert result.documents[0].image_url is None
    assert result.warnings == ()


def test_disabled_policy_strips_a_valid_url() -> None:
    result = apply_image_policy(
        [_doc("https://example.com/fixtures/item.png", "Fixture image")],
        attach_when_present=False,
    )
    assert result.documents[0].image_url is None
    assert result.documents[0].image_alt is None
    assert result.warnings == ()
