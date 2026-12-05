"""Summarizer registry. `none` is the default and does not import the Grok plugin."""

from collections.abc import Mapping, Sequence
from typing import Protocol, assert_never

from topicbrief.config import SummarizeConfig, TopicConfig
from topicbrief.models import SourceDocument
from topicbrief.summarize.passthrough import PassthroughSummarizer


class Summarizer(Protocol):
    def summarize(
        self,
        topic: TopicConfig,
        documents: Sequence[SourceDocument],
    ) -> tuple[str | None, tuple[SourceDocument, ...]]:
        """Return an overview and documents. `none` leaves source summaries unchanged."""


def build_summarizer(config: SummarizeConfig, env: Mapping[str, str]) -> Summarizer:
    if config.provider == "none":
        return PassthroughSummarizer()
    if config.provider == "grok":
        from topicbrief.summarize.grok import GrokSummarizer

        return GrokSummarizer(
            model=config.model,
            timeout_seconds=config.timeout_seconds,
            env=env,
        )
    assert_never(config.provider)
