"""CLI commands used in the README."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from topicbrief.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_validate_sample_and_arxiv_configs(
    sample_config: Path, arxiv_config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate", "--config", str(sample_config)]) == 0
    sample_out = capsys.readouterr().out
    assert "topic: ai-research" in sample_out
    assert "summarizer: none" in sample_out
    assert main(["validate", "-c", str(arxiv_config)]) == 0
    assert "summarizer: none" in capsys.readouterr().out


def test_validate_failure_returns_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = tmp_path / "missing.yaml"
    assert main(["validate", "--config", str(missing)]) == 2
    assert "error:" in capsys.readouterr().err


def test_run_writes_the_sample_briefing(
    tmp_path: Path, sample_config: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["run", "--config", str(sample_config), "--output", str(tmp_path)])
    assert code == 0
    output = capsys.readouterr().out
    assert "kept: 3" in output
    assert "duplicates_removed: 2" in output
    assert "summarizer: none" in output
    assert (tmp_path / "ai-research.md").is_file()
    assert (tmp_path / "ai-research.html").is_file()
    assert (tmp_path / "ai-research.email.html").is_file()


def test_module_validate_from_a_subprocess(sample_config: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env.pop("XAI_API_KEY", None)
    env.pop("GROK_API_KEY", None)
    completed = subprocess.run(
        [sys.executable, "-m", "topicbrief", "validate", "--config", str(sample_config)],
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT,
        env=env,
    )
    assert completed.returncode == 0
    assert "topic: ai-research" in completed.stdout


def test_help_and_missing_args_exit() -> None:
    with pytest.raises(SystemExit) as help_exit:
        main(["--help"])
    assert help_exit.value.code == 0
    with pytest.raises(SystemExit) as missing:
        main(["run"])
    assert missing.value.code == 2
