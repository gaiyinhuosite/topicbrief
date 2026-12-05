"""Gather, dedupe, apply the image policy, optionally summarize, and render."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from topicbrief.config import BriefingConfig, load_config
from topicbrief.dedupe import dedupe_documents
from topicbrief.images import apply_image_policy
from topicbrief.models import Briefing, SourceDocument
from topicbrief.render import write_outputs
from topicbrief.sources import build_source
from topicbrief.summarize import build_summarizer


@dataclass(frozen=True, slots=True)
class RunResult:
    briefing: Briefing
    outputs: tuple[Path, ...]
    warnings: tuple[str, ...]


def build_briefing(
    config: BriefingConfig,
    *,
    config_dir: Path,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[Briefing, tuple[str, ...]]:
    """Run the pipeline through summarization. This does not write files."""
    warnings: list[str] = []
    gathered: list[SourceDocument] = []
    for source in config.sources:
        result = build_source(source, config_dir=config_dir).gather()
        gathered.extend(result.documents)
        warnings.extend(result.warnings)
    deduped = dedupe_documents(gathered, config.dedupe.strategy)
    images = apply_image_policy(
        deduped.kept,
        attach_when_present=config.images.attach_when_present,
    )
    warnings.extend(images.warnings)
    environment = os.environ if env is None else env
    overview, documents = build_summarizer(config.summarize, environment).summarize(
        config.topic,
        images.documents,
    )
    generated_at = now if now is not None else datetime.now(UTC)
    briefing = Briefing(
        topic_id=config.topic.id,
        title=config.topic.title,
        description=config.topic.description,
        language=config.topic.language,
        generated_at=generated_at,
        documents=documents,
        overview=overview,
        duplicates_removed=len(deduped.removed),
        summarizer=config.summarize.provider,
    )
    return briefing, tuple(warnings)


def run_briefing(
    config_path: Path,
    *,
    output_dir: Path | None = None,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> RunResult:
    """Load a config, build a briefing, and write the selected formats."""
    config = load_config(config_path)
    briefing, warnings = build_briefing(
        config,
        config_dir=config_path.parent,
        now=now,
        env=env,
    )
    directory = resolve_output_directory(config, config_path.parent, output_dir)
    outputs = write_outputs(briefing, formats=config.render.formats, directory=directory)
    return RunResult(briefing, outputs, warnings)


def resolve_output_directory(
    config: BriefingConfig,
    config_dir: Path,
    override: Path | None,
) -> Path:
    if override is not None:
        return override
    raw = Path(config.output.directory)
    if raw.is_absolute():
        return raw
    return (config_dir / raw).resolve()
