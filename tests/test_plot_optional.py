"""Optional-matplotlib behavior tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_OPTIONAL_DEPENDENCY

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF_RUN = FIXTURES / "scf_si_gamma"
SI_RUN = FIXTURES / "pdos_si_gamma"


def test_core_import_and_extraction_without_matplotlib():
    code = """
import contextlib
import io
import sys

sys.modules["matplotlib"] = None
sys.modules["matplotlib.pyplot"] = None

import ares_tools
import ares_tools.plotting
from ares_tools.cli import main

buffer = io.StringIO()
with contextlib.redirect_stdout(buffer):
    result = main(["bands", "extract", "--dir", sys.argv[1], "--format", "json"])
print(result)
"""
    result = subprocess.run(
        [sys.executable, "-c", code, str(SCF_RUN)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.strip() == "0"


@pytest.mark.parametrize(
    ("command", "run"),
    [
        ("bands", SCF_RUN),
        ("dos", SI_RUN),
    ],
)
def test_plot_command_reports_missing_matplotlib(
    monkeypatch,
    tmp_path,
    capsys,
    command,
    run,
):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)
    target = tmp_path / f"{command}.png"

    result = main(
        [
            command,
            "plot",
            "--dir",
            str(run),
            "--output",
            str(target),
        ]
    )
    captured = capsys.readouterr()

    assert result == EXIT_OPTIONAL_DEPENDENCY
    assert captured.out == ""
    assert captured.err
    assert 'python -m pip install "ares-tools[plot]"' in captured.err
    assert not target.exists()


def test_cli_parser_is_available_without_matplotlib(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)

    assert main(["bands", "plot", "--help"]) == 0
    captured = capsys.readouterr()

    assert "output image" in captured.out
    assert captured.err == ""
