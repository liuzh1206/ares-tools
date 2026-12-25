"""CLI 入口点和子进程集成测试。"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import sysconfig

import pytest

from ares_tools import __version__
from ares_tools.core.schemas import ARES_REPORT_SCHEMA

EXPECTED_VERSION = f"arestools {__version__} (ARES report schema {ARES_REPORT_SCHEMA})\n"


def _run_module(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "ares_tools", *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_python_module_version():
    result = _run_module("--version")
    assert result.returncode == 0
    assert result.stdout == EXPECTED_VERSION
    assert result.stderr == ""


def test_python_module_no_args_non_tty():
    result = _run_module()
    assert result.returncode == 2
    assert "usage: arestools" in result.stdout
    assert "non-interactive" in result.stderr


def test_python_module_removed_menu_flag():
    result = _run_module("--menu")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "unrecognized arguments: --menu" in result.stderr


def _console_script() -> pathlib.Path | None:
    scripts_dir = pathlib.Path(sysconfig.get_path("scripts"))
    for name in ("arestools", "arestools.exe"):
        candidate = scripts_dir / name
        if candidate.exists():
            return candidate
    return None


def test_console_script_version():
    script = _console_script()
    if script is None:
        pytest.skip("console script is not installed in this environment")
    result = subprocess.run(
        [str(script), "--version"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert result.stdout == EXPECTED_VERSION
    assert result.stderr == ""
