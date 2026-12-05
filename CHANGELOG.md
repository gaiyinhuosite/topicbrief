# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-05

### Added

- YAML and TOML topic configs with schema version 1.
- Offline fixture source, plus RSS/Atom and arXiv adapters behind a source interface.
- URL and title deduplication. The first document in source order is kept.
- Image attachment only when a source document already includes an absolute http(s) image URL.
- Markdown, self-contained HTML, and email-ready HTML renderers.
- Optional Grok/xAI summarizer plugin. It is not used unless `summarize.provider` is `grok` and an API key is set.
- Sample topic `topics/ai-research.yaml` with synthetic fixtures.
- Sample arXiv topic `topics/arxiv-cs-ai.yaml` for a public source. CI does not run it.

[0.1.0]: https://github.com/gaiyinhuosite/topicbrief/releases/tag/v0.1.0
