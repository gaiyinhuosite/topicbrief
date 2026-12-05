"""Source adapter interface. Live adapters fetch only inside `gather`."""

from dataclasses import dataclass
from typing import Protocol

from topicbrief.models import SourceDocument


@dataclass(frozen=True, slots=True)
class GatherResult:
    documents: tuple[SourceDocument, ...]
    warnings: tuple[str, ...] = ()


class SourceAdapter(Protocol):
    def gather(self) -> GatherResult:
        """Return documents in source order. Do not invent missing fields."""
