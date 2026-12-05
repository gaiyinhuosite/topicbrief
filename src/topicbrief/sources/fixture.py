"""Offline JSON fixture source used by the sample topic and the tests."""

import json
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from topicbrief.config import FixtureSourceConfig
from topicbrief.errors import SourceError
from topicbrief.images import valid_image_url
from topicbrief.models import SourceDocument
from topicbrief.sources.base import GatherResult


class FixtureDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=500)
    url: str
    published_at: datetime | None = None
    summary: str | None = None
    authors: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    image_url: str | None = None
    image_alt: str | None = None

    @field_validator("url")
    @classmethod
    def http_url(cls, value: str) -> str:
        from topicbrief.images import valid_http_url

        accepted = valid_http_url(value)
        if accepted is None:
            raise ValueError("must be an absolute http(s) URL")
        return accepted

    @field_validator("image_url")
    @classmethod
    def http_image_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        accepted = valid_image_url(value)
        if accepted is None:
            raise ValueError("must be an absolute http(s) URL")
        return accepted

    @field_validator("published_at")
    @classmethod
    def timezone_required(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("published_at must include a timezone")
        return value

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped

    @field_validator("summary", "image_alt")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("authors", "tags")
    @classmethod
    def strip_items(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(item.strip() for item in value if item.strip())


class FixtureFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documents: list[FixtureDocument]


class FixtureSource:
    def __init__(self, config: FixtureSourceConfig, *, config_dir: Path) -> None:
        self._config = config
        self._config_dir = config_dir

    def gather(self) -> GatherResult:
        path = _resolve(self._config.path, self._config_dir)
        if not path.is_file():
            raise SourceError(f"{self._config.id}: fixture file not found: {path}")
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise SourceError(f"{self._config.id}: fixture file is not JSON: {path}") from exc
        try:
            parsed = FixtureFile.model_validate(payload)
        except ValidationError as exc:
            raise SourceError(f"{self._config.id}: invalid fixture file\n{exc}") from exc
        identifiers = [document.id for document in parsed.documents]
        if len(identifiers) != len(set(identifiers)):
            raise SourceError(f"{self._config.id}: fixture document ids must be unique")
        documents = tuple(
            SourceDocument(
                id=document.id,
                title=document.title,
                url=document.url,
                source_id=self._config.id,
                published_at=document.published_at,
                summary=document.summary,
                authors=document.authors,
                tags=document.tags,
                image_url=document.image_url,
                image_alt=document.image_alt,
            )
            for document in parsed.documents
        )
        return GatherResult(documents)


def _resolve(raw: str, config_dir: Path) -> Path:
    path = Path(raw)
    if path.is_absolute():
        return path
    return config_dir / path
