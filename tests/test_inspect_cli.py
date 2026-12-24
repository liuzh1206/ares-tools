"""CLI tests for the inspect command."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_IO

FIXTURE_RUN = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma"


def test_inspect_text_output(capsys):
    assert main(["inspect", "--dir", str(FIXTURE_RUN)]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert f"directory: {FIXTURE_RUN.resolve()}" in captured.out
    assert "calculation: scf" in captured.out
    assert "status: completed" in captured.out
    assert "converged: true" in captured.out
    assert "nkpoints: 1" in captured.out
    assert "nbands: 8" in captured.out
    assert "nspin: 1" in captured.out
    assert "artifacts:" in captured.out
    assert "report exists" in captured.out
    assert "log missing" in captured.out


def test_inspect_json_output(capsys):
    assert main(["inspect", "--dir", str(FIXTURE_RUN), "--json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert list(payload) == [
        "schema",
        "directory",
        "config",
        "report",
        "calculation",
        "status",
        "converged",
        "prefix",
        "outdir",
        "nkpoints",
        "nbands",
        "nspin",
        "artifacts",
    ]
    assert payload["schema"] == 1
    assert payload["calculation"] == "scf"
    assert payload["status"] == "completed"
    assert payload["converged"] is True
    assert payload["nkpoints"] == 1
    assert payload["nbands"] == 8
    assert payload["nspin"] == 1


def test_inspect_missing_report_returns_artifact_exit_code(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control]\n", encoding="utf-8")

    assert main(["inspect", "--dir", str(run)]) == EXIT_ARTIFACT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "ARES report not found" in captured.err
    assert "Hint:" in captured.err


def test_inspect_unsupported_schema_returns_artifact_exit_code(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control]\n", encoding="utf-8")
    (run / "ares.json").write_text(
        json.dumps(
            {
                "schema": 2,
                "calculation": "scf",
                "status": "completed",
                "summary": {"converged": True},
                "artifacts": [],
            }
        ),
        encoding="utf-8",
    )

    assert main(["inspect", "--dir", str(run), "--json"]) == EXIT_ARTIFACT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "unsupported schema 2" in captured.err


def test_inspect_missing_config_returns_io_exit_code(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()

    assert main(["inspect", "--dir", str(run)]) == EXIT_IO
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "cannot read configuration file" in captured.err


def test_inspect_subprocess_non_tty_does_not_wait():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ares_tools",
            "inspect",
            "--dir",
            str(FIXTURE_RUN),
            "--json",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert result.stderr == ""
    assert json.loads(result.stdout)["schema"] == 1
