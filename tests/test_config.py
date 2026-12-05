"""Topic config validation for YAML and TOML."""

from pathlib import Path

import pytest

from topicbrief.config import load_config
from topicbrief.errors import ConfigError


def test_sample_and_arxiv_configs_load(sample_config: Path, arxiv_config: Path) -> None:
    sample = load_config(sample_config)
    assert sample.schema_version == 1
    assert sample.topic.id == "ai-research"
    assert sample.sources[0].type == "fixture"
    assert sample.dedupe.strategy == "url_or_title"
    assert sample.images.attach_when_present is True
    assert sample.summarize.provider == "none"
    assert sample.render.formats == ("markdown", "html", "email")

    arxiv = load_config(arxiv_config)
    assert arxiv.sources[0].type == "arxiv"
    assert arxiv.sources[0].query == "cat:cs.AI"
    assert arxiv.summarize.provider == "none"


def test_toml_config_loads(tmp_path: Path) -> None:
    path = tmp_path / "topic.toml"
    path.write_text(
        """
schema_version = 1

[topic]
id = "sample-topic"
title = "Sample"
description = "A synthetic topic used by the config test."

[[sources]]
id = "fixtures"
type = "fixture"
path = "documents.json"

[dedupe]
strategy = "url"

[images]
attach_when_present = false

[summarize]
provider = "grok"
model = "grok-4.7"

[render]
formats = ["markdown"]

[output]
directory = "out"
""".strip()
        + "\n",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.topic.language == "en"
    assert config.summarize.provider == "grok"
    assert config.summarize.model == "grok-4.7"
    assert config.render.formats == ("markdown",)
    assert config.images.attach_when_present is False


@pytest.mark.parametrize(
    ("text", "suffix"),
    [
        ("schema_version: 2\n", ".yaml"),
        ("[]\n", ".yaml"),
        ("not: [valid\n", ".yaml"),
        ("schema_version = 1\n", ".json"),
    ],
)
def test_rejects_unusable_files(tmp_path: Path, text: str, suffix: str) -> None:
    path = tmp_path / f"topic{suffix}"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(path)


def test_rejects_unknown_fields_bad_ids_and_duplicate_sources(tmp_path: Path) -> None:
    path = tmp_path / "topic.yaml"
    path.write_text(
        """
schema_version: 1
topic:
  id: Bad Id
  title: Sample
  description: Synthetic.
  nickname: no
sources:
  - id: one
    type: fixture
    path: a.json
  - id: one
    type: fixture
    path: b.json
dedupe:
  strategy: fuzzy
render:
  formats: [markdown, markdown]
summarize:
  provider: none
  api_key: secret
""".strip()
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError) as caught:
        load_config(path)
    message = str(caught.value)
    assert "api_key" in message or "extra" in message.lower() or "nickname" in message


def test_rejects_non_http_rss_url(tmp_path: Path) -> None:
    path = tmp_path / "topic.yaml"
    path.write_text(
        """
schema_version: 1
topic:
  id: sample-topic
  title: Sample
  description: Synthetic.
sources:
  - id: feed
    type: rss
    url: javascript:alert(1)
""".strip()
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(tmp_path / "missing.yaml")
