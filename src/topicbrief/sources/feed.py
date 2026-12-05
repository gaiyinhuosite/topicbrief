"""Pure RSS 2.0 and Atom parsers. They do not open sockets."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from topicbrief.errors import SourceError
from topicbrief.images import valid_http_url, valid_image_url
from topicbrief.models import SourceDocument

_MEDIA_NS = "http://search.yahoo.com/mrss/"


@dataclass(frozen=True, slots=True)
class ParsedFeed:
    documents: tuple[SourceDocument, ...]
    skipped: int


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def text(self) -> str:
        return " ".join("".join(self._parts).split())


def parse_feed(payload: bytes, *, source_id: str, max_items: int) -> ParsedFeed:
    """Parse a feed body. Items without a title or an absolute http(s) link are skipped."""
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise SourceError(f"{source_id}: feed XML could not be parsed") from exc
    kind = _local_name(root.tag)
    if kind == "rss":
        channel = _first(root, "channel")
        if channel is None:
            raise SourceError(f"{source_id}: RSS feed has no channel")
        items = [_rss_item(element, source_id) for element in _children(channel, "item")]
    elif kind == "feed":
        items = [_atom_entry(element, source_id) for element in _children(root, "entry")]
    else:
        raise SourceError(f"{source_id}: expected an RSS or Atom feed")
    documents = [item for item in items if item is not None][:max_items]
    skipped = sum(1 for item in items if item is None)
    return ParsedFeed(tuple(documents), skipped)


def _rss_item(item: ET.Element, source_id: str) -> SourceDocument | None:
    title = _html_text(item, "title")
    link = valid_http_url(_raw_text(item, "link")) or valid_http_url(_raw_text(item, "guid"))
    if not title or link is None:
        return None
    summary = _html_text(item, "description") or _encoded_text(item)
    image_url, image_alt = _rss_image(item)
    return _document(
        source_id=source_id,
        identifier=_raw_text(item, "guid") or link,
        title=title,
        url=link,
        summary=summary,
        published_at=_parse_datetime(_raw_text(item, "pubDate")),
        authors=_person_names(item, "author", "creator"),
        image_url=image_url,
        image_alt=image_alt,
    )


def _atom_entry(entry: ET.Element, source_id: str) -> SourceDocument | None:
    title = _html_text(entry, "title")
    link = _atom_link(entry)
    if not title or link is None:
        return None
    summary = _html_text(entry, "summary") or _html_text(entry, "content")
    published = _parse_datetime(_raw_text(entry, "published")) or _parse_datetime(
        _raw_text(entry, "updated")
    )
    return _document(
        source_id=source_id,
        identifier=_raw_text(entry, "id") or link,
        title=title,
        url=link,
        summary=summary,
        published_at=published,
        authors=_atom_authors(entry),
        image_url=None,
        image_alt=None,
    )


def _document(
    *,
    source_id: str,
    identifier: str,
    title: str,
    url: str,
    summary: str,
    published_at: datetime | None,
    authors: tuple[str, ...],
    image_url: str | None,
    image_alt: str | None,
) -> SourceDocument:
    return SourceDocument(
        id=identifier or url,
        title=title,
        url=url,
        source_id=source_id,
        published_at=published_at,
        summary=summary or None,
        authors=authors,
        image_url=image_url,
        image_alt=image_alt,
    )


def _rss_image(item: ET.Element) -> tuple[str | None, str | None]:
    for child in list(item):
        if child.tag != f"{{{_MEDIA_NS}}}content":
            continue
        medium = (child.get("medium") or "").lower()
        mime = (child.get("type") or "").lower()
        if medium == "image" or mime.startswith("image/"):
            url = valid_image_url(child.get("url"))
            if url:
                return url, _attribute_text(child.get("description"))
    for child in list(item):
        if child.tag == f"{{{_MEDIA_NS}}}thumbnail":
            url = valid_image_url(child.get("url"))
            if url:
                return url, None
    for child in _children(item, "enclosure"):
        mime = (child.get("type") or "").lower()
        if mime.startswith("image/"):
            url = valid_image_url(child.get("url"))
            if url:
                return url, None
    return None, None


def _atom_link(entry: ET.Element) -> str | None:
    fallback: str | None = None
    for link in _children(entry, "link"):
        href = valid_http_url(link.get("href"))
        if href is None:
            continue
        rel = link.get("rel") or "alternate"
        kind = (link.get("type") or "").lower()
        if rel == "alternate" and (not kind or "html" in kind or kind.startswith("text/")):
            return href
        if rel == "alternate" and fallback is None:
            fallback = href
    return fallback


def _atom_authors(entry: ET.Element) -> tuple[str, ...]:
    names: list[str] = []
    for author in _children(entry, "author"):
        name = _html_text(author, "name")
        if name:
            names.append(name)
    return tuple(names)


def _person_names(item: ET.Element, *names: str) -> tuple[str, ...]:
    found: list[str] = []
    for name in names:
        text = _html_text(item, name)
        if text:
            found.append(text)
    return tuple(found)


def _encoded_text(item: ET.Element) -> str:
    for child in list(item):
        if _local_name(child.tag) == "encoded":
            return _html_to_text("".join(child.itertext()))
    return ""


def _children(parent: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in list(parent) if _local_name(child.tag) == name]


def _first(parent: ET.Element, name: str) -> ET.Element | None:
    matches = _children(parent, name)
    if not matches:
        return None
    return matches[0]


def _raw_text(parent: ET.Element, name: str) -> str:
    element = _first(parent, name)
    if element is None:
        return ""
    return " ".join("".join(element.itertext()).split())


def _html_text(parent: ET.Element, name: str) -> str:
    element = _first(parent, name)
    if element is None:
        return ""
    return _html_to_text("".join(element.itertext()))


def _html_to_text(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value)
    parser.close()
    return parser.text()


def _attribute_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = " ".join(value.split())
    return text or None


def _parse_datetime(value: str) -> datetime | None:
    text = value.strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        parsed = None
    if parsed is None:
        try:
            parsed = parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError, OverflowError):
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag
