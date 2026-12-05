"""Command line interface for topicbrief."""

import argparse
import sys
import traceback
from pathlib import Path

from topicbrief import __version__
from topicbrief.config import load_config
from topicbrief.errors import TopicBriefError
from topicbrief.pipeline import run_briefing


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            return _validate(args.config)
        if args.command == "run":
            return _run(args.config, output=args.output, verbose=args.verbose)
    except TopicBriefError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if getattr(args, "verbose", False):
            traceback.print_exc()
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"error: unknown command {args.command}", file=sys.stderr)
    return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="topicbrief",
        description="Gather sources for a topic and render a briefing.",
    )
    parser.add_argument("--version", action="version", version=f"topicbrief {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    run_parser = commands.add_parser("run", help="Gather, dedupe, and render a briefing")
    run_parser.add_argument(
        "--config", "-c", required=True, type=Path, help="YAML or TOML topic config"
    )
    run_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Override the output directory. Relative paths start at the current directory.",
    )
    run_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Include tracebacks for expected errors"
    )

    validate_parser = commands.add_parser("validate", help="Check a topic config and exit")
    validate_parser.add_argument(
        "--config", "-c", required=True, type=Path, help="YAML or TOML topic config"
    )
    return parser


def _validate(path: Path) -> int:
    config = load_config(path)
    formats = ", ".join(config.render.formats)
    print(f"ok: {path}")
    print(f"topic: {config.topic.id}")
    print(f"sources: {len(config.sources)}")
    print(f"formats: {formats}")
    print(f"summarizer: {config.summarize.provider}")
    return 0


def _run(path: Path, *, output: Path | None, verbose: bool) -> int:
    del verbose
    result = run_briefing(path, output_dir=output)
    for warning in result.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    briefing = result.briefing
    print(f"topic: {briefing.topic_id}")
    print(f"kept: {len(briefing.documents)}")
    print(f"duplicates_removed: {briefing.duplicates_removed}")
    print(f"summarizer: {briefing.summarizer}")
    for written in result.outputs:
        print(f"wrote {_display_path(written)}")
    return 0


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)
