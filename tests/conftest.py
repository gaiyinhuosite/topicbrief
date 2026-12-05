"""Shared paths and an offline guard for the test suite."""

import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo_root() -> Path:
    return ROOT


@pytest.fixture
def sample_config() -> Path:
    return ROOT / "topics" / "ai-research.yaml"


@pytest.fixture
def arxiv_config() -> Path:
    return ROOT / "topics" / "arxiv-cs-ai.yaml"


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail if a test reaches the live HTTP helpers or opens a TCP connection."""

    def blocked(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("network is disabled in tests")

    monkeypatch.setattr("topicbrief.http.fetch_bytes", blocked)
    monkeypatch.setattr("topicbrief.http.post_json", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
