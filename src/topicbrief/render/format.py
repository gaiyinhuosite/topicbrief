"""Shared plain-text helpers for Markdown and HTML."""

from datetime import UTC, datetime


def format_timestamp(value: datetime) -> str:
    moment = value.astimezone(UTC)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def iso_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds")


def paragraphs(value: str) -> list[str]:
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    blocks: list[str] = []
    for block in normalized.split("\n\n"):
        text = " ".join(block.split())
        if text:
            blocks.append(text)
    return blocks


def single_line(value: str) -> str:
    return " ".join(value.split())


_MARKDOWN_ESCAPES = str.maketrans(
    {
        "\\": "\\\\",
        "*": "\\*",
        "_": "\\_",
        "`": "\\`",
        "[": "\\[",
        "]": "\\]",
        "<": "&lt;",
        ">": "&gt;",
        "&": "&amp;",
    }
)


def escape_markdown(value: str) -> str:
    """Escape text that should stay plain when a Markdown reader renders it."""
    return value.translate(_MARKDOWN_ESCAPES)


def summarizer_note(name: str) -> str:
    if name == "none":
        return "Item text is copied from sources. topicbrief did not generate a summary."
    return (
        f"Overview and item summaries come from the optional {name} plugin, "
        "using only the source fields that were sent to it."
    )
