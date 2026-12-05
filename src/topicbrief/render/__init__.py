"""Write the formats selected in a topic config."""

from collections.abc import Sequence
from pathlib import Path

from topicbrief.models import Briefing
from topicbrief.render.html import render_email, render_html
from topicbrief.render.markdown import render_markdown

_WRITERS = {
    "markdown": (".md", render_markdown),
    "html": (".html", render_html),
    "email": (".email.html", render_email),
}


def write_outputs(
    briefing: Briefing,
    *,
    formats: Sequence[str],
    directory: Path,
) -> tuple[Path, ...]:
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in formats:
        suffix, render = _WRITERS[name]
        path = directory / f"{briefing.topic_id}{suffix}"
        path.write_text(render(briefing), encoding="utf-8")
        written.append(path)
    return tuple(written)
