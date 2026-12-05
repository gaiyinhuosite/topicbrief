# Contributing

Thanks for helping topicbrief stay a tool other people can fork for their own topic.

## Setup

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Before a pull request:

```bash
ruff check .
ruff format --check .
mypy src
python -m pytest
topicbrief run --config topics/ai-research.yaml
```

Ruff formats and lints Python. mypy typechecks `src`. The test suite is offline and refuses network access.

## Pull requests

- Describe the user-facing change and how you tested it.
- Add or update tests for dedupe, rendering, config validation, and any new adapter.
- Keep `summarize.provider: none` working with no API key.
- Put live HTTP behind `SourceAdapter.gather` or the Grok transport. Parser tests should use fixture bytes.
- Do not add real news, quotations, or image URLs. Synthetic fixtures use `https://example.com`.
- Do not commit secrets. API keys stay in the environment. Update `.env.example` only with variable names.
- Add a `CHANGELOG.md` entry under `Unreleased` for a user-visible change.
- Keep `AGENTS.md` under 200 lines. It is the agent-facing source of truth. `CLAUDE.md` should only point at it and hold Claude-specific notes.

## Sources and summaries

A new source needs a config model, a `gather()` implementation, and a pure parser test. Copy title, URL, summary, authors, time, and image URL only when the payload has them.

The default summarizer copies source text. The Grok plugin is optional. Do not make it the default, and do not call it from tests.

## Reporting issues

Use the bug and feature templates. Security reports go through GitHub private vulnerability reporting. See `SECURITY.md`. This project does not publish a personal contact email.
