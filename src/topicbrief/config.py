"""Topic config schema and YAML/TOML loader."""

import tomllib
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from topicbrief.errors import ConfigError
from topicbrief.images import valid_http_url

_ID_PATTERN = r"^[a-z0-9][a-z0-9-]{0,62}$"
_LANGUAGE_PATTERN = r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$"
FormatName = Literal["markdown", "html", "email"]


class TopicConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=_ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", pattern=_LANGUAGE_PATTERN)

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class FixtureSourceConfig(BaseModel):
    """JSON file of documents. Paths are relative to the config file."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=_ID_PATTERN)
    type: Literal["fixture"]
    path: str = Field(min_length=1)


class RssSourceConfig(BaseModel):
    """Public RSS 2.0 or Atom feed. Fetching happens only when this source is gathered."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=_ID_PATTERN)
    type: Literal["rss"]
    url: str = Field(min_length=1)
    max_items: int = Field(default=20, ge=1, le=100)
    timeout_seconds: float = Field(default=20, gt=0, le=120)

    @field_validator("url")
    @classmethod
    def absolute_http_url(cls, value: str) -> str:
        return _require_http_url(value)


class ArxivSourceConfig(BaseModel):
    """Public arXiv API query. Fetching happens only when this source is gathered."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=_ID_PATTERN)
    type: Literal["arxiv"]
    query: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=10, ge=1, le=50)
    sort_by: Literal["relevance", "lastUpdatedDate", "submittedDate"] = "submittedDate"
    sort_order: Literal["ascending", "descending"] = "descending"
    timeout_seconds: float = Field(default=20, gt=0, le=120)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


SourceConfig = Annotated[
    FixtureSourceConfig | RssSourceConfig | ArxivSourceConfig,
    Field(discriminator="type"),
]


class DedupeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy: Literal["url", "title", "url_or_title"] = "url_or_title"


class ImagesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attach_when_present: bool = True


class SummarizeConfig(BaseModel):
    """`none` copies source text. `grok` is the optional plugin and is never implied."""

    model_config = ConfigDict(extra="forbid")

    provider: Literal["none", "grok"] = "none"
    model: str = Field(default="grok-4.7", pattern=r"^[A-Za-z0-9._:-]{1,100}$")
    timeout_seconds: float = Field(default=120, gt=0, le=600)


class RenderConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    formats: tuple[FormatName, ...] = ("markdown", "html", "email")

    @field_validator("formats")
    @classmethod
    def unique_formats(cls, value: tuple[FormatName, ...]) -> tuple[FormatName, ...]:
        if not value:
            raise ValueError("must list at least one format")
        if len(set(value)) != len(value):
            raise ValueError("must not contain duplicates")
        return value


class OutputConfig(BaseModel):
    """Relative directories are resolved from the config file's directory."""

    model_config = ConfigDict(extra="forbid")

    directory: str = "output"

    @field_validator("directory")
    @classmethod
    def non_empty_directory(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be empty")
        return stripped


class BriefingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    topic: TopicConfig
    sources: list[SourceConfig] = Field(min_length=1)
    dedupe: DedupeConfig = Field(default_factory=DedupeConfig)
    images: ImagesConfig = Field(default_factory=ImagesConfig)
    summarize: SummarizeConfig = Field(default_factory=SummarizeConfig)
    render: RenderConfig = Field(default_factory=RenderConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)

    @model_validator(mode="after")
    def unique_source_ids(self) -> Self:
        identifiers = [source.id for source in self.sources]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("source ids must be unique")
        return self


def load_config(path: Path) -> BriefingConfig:
    """Load a `.yaml`, `.yml`, or `.toml` topic config."""
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    text = path.read_text(encoding="utf-8")
    data = _parse_config_text(text, suffix=path.suffix.lower())
    try:
        return BriefingConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(_format_validation_error(exc)) from exc


def _parse_config_text(text: str, *, suffix: str) -> object:
    if suffix in {".yaml", ".yml"}:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise ConfigError(f"Could not parse YAML: {exc}") from exc
    elif suffix == ".toml":
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise ConfigError(f"Could not parse TOML: {exc}") from exc
    else:
        raise ConfigError("Config must be a .yaml, .yml, or .toml file")
    if not isinstance(data, dict):
        raise ConfigError("Config root must be a mapping")
    return data


def _format_validation_error(exc: ValidationError) -> str:
    lines = ["Invalid topic config:"]
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"]) or "(root)"
        lines.append(f"  {location}: {error['msg']}")
    return "\n".join(lines)


def _require_http_url(value: str) -> str:
    accepted = valid_http_url(value)
    if accepted is None:
        raise ValueError("must be an absolute http(s) URL")
    return accepted
