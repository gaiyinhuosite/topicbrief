"""Image policy: keep a URL only when the source already supplied an http(s) one.

topicbrief does not search for images, download them, or invent URLs.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urlsplit

from topicbrief.models import SourceDocument


@dataclass(frozen=True, slots=True)
class ImagePolicyResult:
    documents: tuple[SourceDocument, ...]
    warnings: tuple[str, ...]


def valid_http_url(url: str | None) -> str | None:
    """Return the stripped URL when it is absolute http or https, otherwise None."""
    if url is None:
        return None
    candidate = url.strip()
    if not candidate or any(character.isspace() for character in candidate):
        return None
    parts = urlsplit(candidate)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        return None
    return candidate


def valid_image_url(url: str | None) -> str | None:
    """Image URLs use the same absolute http(s) rule. The file is not fetched."""
    return valid_http_url(url)


def apply_image_policy(
    documents: Sequence[SourceDocument],
    *,
    attach_when_present: bool,
) -> ImagePolicyResult:
    """Drop missing or non-http image URLs. Never replace them with another URL."""
    kept: list[SourceDocument] = []
    warnings: list[str] = []
    for document in documents:
        if not attach_when_present or not document.image_url:
            kept.append(document.replace(image_url=None, image_alt=None))
            continue
        accepted = valid_image_url(document.image_url)
        if accepted is None:
            warnings.append(
                f"{document.id}: ignored an image URL that is not an absolute http(s) URL"
            )
            kept.append(document.replace(image_url=None, image_alt=None))
            continue
        alt = document.title
        if document.image_alt and document.image_alt.strip():
            alt = document.image_alt.strip()
        kept.append(document.replace(image_url=accepted, image_alt=alt))
    return ImagePolicyResult(tuple(kept), tuple(warnings))
