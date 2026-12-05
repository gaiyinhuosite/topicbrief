"""Source registry. Adding a source means a config model plus a `gather` implementation."""

from pathlib import Path
from typing import assert_never

from topicbrief.config import (
    ArxivSourceConfig,
    FixtureSourceConfig,
    RssSourceConfig,
    SourceConfig,
)
from topicbrief.sources.arxiv import ArxivSource
from topicbrief.sources.base import SourceAdapter
from topicbrief.sources.fixture import FixtureSource
from topicbrief.sources.rss import RssSource


def build_source(config: SourceConfig, *, config_dir: Path) -> SourceAdapter:
    if isinstance(config, FixtureSourceConfig):
        return FixtureSource(config, config_dir=config_dir)
    if isinstance(config, RssSourceConfig):
        return RssSource(config)
    if isinstance(config, ArxivSourceConfig):
        return ArxivSource(config)
    assert_never(config)
