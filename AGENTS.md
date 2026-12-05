# AGENTS.md

This file is the source of truth for agents working in this repository. If another agent file disagrees with it, follow this file.

## What this is

topicbrief turns a YAML or TOML topic config into a briefing. It gathers documents, deduplicates them, keeps an image only when the source already supplied an absolute http(s) URL, optionally calls the Grok plugin, and writes Markdown, HTML, and email HTML.

The supported interface for 0.1 is the `topicbrief` CLI. Python imports may change.

## Commands

From the repository root, with Python 3.11+:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
python -m pytest
topicbrief validate --config topics/ai-research.yaml
topicbrief run --config topics/ai-research.yaml
```

CI runs the same lint, format, typecheck, and test commands on pull requests and on pushes to `main`. CI must stay offline. Do not add a test that calls arXiv, a live feed, or the xAI API.

## Invariants

- Do not invent news, quotations, or image URLs. Fixture text is synthetic. Fixture URLs use `https://example.com` only.
- Render fields that came from the source. If a document has no summary, say that the source did not provide one.
- Attach an image only when the document already has an absolute `http` or `https` image URL. Never search for images and never download them in the core pipeline.
- `summarize.provider: none` is the default. It must not read API keys or open a network connection.
- The Grok plugin is optional. It reads `XAI_API_KEY`, then `GROK_API_KEY`, from the environment only. Do not put keys in config, tests, docs, or commits.
- Live RSS and arXiv adapters implement `SourceAdapter`. HTTP stays inside `gather`. Parser tests use saved XML.
- The sample config at `topics/ai-research.yaml` must keep working with `env={}`.
- Do not commit `.env`. `.env.example` lists variable names only.

## Layout

- `src/topicbrief/config.py` loads and validates topic files.
- `src/topicbrief/pipeline.py` runs gather, dedupe, images, summarize, and render.
- `src/topicbrief/dedupe.py` matches normalized URLs and titles. The first document wins.
- `src/topicbrief/images.py` accepts or drops image URLs.
- `src/topicbrief/sources/` holds the fixture, RSS, and arXiv adapters.
- `src/topicbrief/summarize/` holds the passthrough summarizer and the optional Grok plugin.
- `src/topicbrief/render/` writes Markdown, HTML, and email HTML.
- `topics/` holds sample configs. `fixtures/` holds synthetic documents. `tests/` stays offline.

## Adding a source

1. Add a pydantic model to the `SourceConfig` union with `type` as the discriminator.
2. Implement `gather()` and return only fields the payload contained.
3. Keep HTTP in one method. Parse bytes in a pure function that tests can call.
4. Leave `image_url` empty unless the payload has an image URL.
5. Add a fixture-based test. Do not add a live network test.

## Output and versioning

Escape source text in HTML and Markdown. Keep both HTML files self-contained. User-visible changes go in `CHANGELOG.md`. `pyproject.toml` and `topicbrief.__version__` stay on the same version.

## Secrets

API keys belong in the environment. Error messages that include a response body must redact the key. A topic file that contains `api_key` is invalid.
