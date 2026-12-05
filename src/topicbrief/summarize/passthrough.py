"""Default summarizer. It copies source fields and does not call an API."""

from collections.abc import Sequence

from topicbrief.config import TopicConfig
from topicbrief.models import SourceDocument


class PassthroughSummarizer:
    def summarize(
        self,
        topic: TopicConfig,
        documents: Sequence[SourceDocument],
    ) -> tuple[str | None, tuple[SourceDocument, ...]]:
        del topic
        return None, tuple(documents)
