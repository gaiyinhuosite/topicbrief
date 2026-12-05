"""Repository hygiene that the README and CI depend on."""

import re
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

import topicbrief

ROOT = Path(__file__).resolve().parents[1]


def test_package_metadata_matches_the_mit_license() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["version"] == topicbrief.__version__ == "0.1.0"
    assert project["license"] == "MIT"
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 gaiyinhuosite" in license_text
    assert "Permission is hereby granted" in license_text


def test_readme_order_and_ci_commands() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    english, chinese = readme.split("## 中文", maxsplit=1)
    headings = ["## Install", "## Example", "## Add a topic", "## License"]
    positions = [english.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert "one-off" in english[: positions[0]].lower()
    for heading in ("### 问题", "### 安装", "### 示例", "### 添加主题", "### 许可证"):
        assert heading in chinese
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    for command in ("ruff check .", "ruff format --check .", "mypy src", "python -m pytest"):
        assert command in workflow
        assert command in readme
    assert "pull_request" in workflow
    assert "branches:" in workflow
    assert "main" in workflow
    assert "XAI_API_KEY" not in workflow
    assert "secrets." not in workflow


def test_agent_docs_and_env_example() -> None:
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert len(agents.splitlines()) < 200
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("@AGENTS.md")
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "XAI_API_KEY=" in example
    assert "GROK_API_KEY=" in example
    assert not re.search(r"(XAI_API_KEY|GROK_API_KEY)=\S", example)
    assert ".env" in (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert not (ROOT / ".env").exists()


def test_fixtures_use_the_reserved_example_domain() -> None:
    text = (ROOT / "fixtures/ai-research/documents.json").read_text(encoding="utf-8")
    urls = re.findall(r"https?://[^\s\"']+", text)
    assert urls
    for url in urls:
        assert urlsplit(url).hostname == "example.com"
    assert "Fixture document alpha" in text
