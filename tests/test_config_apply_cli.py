"""CLI tests for config apply."""

from __future__ import annotations

from pathlib import Path

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, EXIT_USAGE

TARGET_TEXT = """# preamble
[CTRL]
CALC = 0

[KPTS]
KMODE = 0
"""


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _apply_args(target: Path, fragment: Path, *extra: str) -> list[str]:
    return [
        "config",
        "apply",
        "--target",
        str(target),
        "--fragment",
        str(fragment),
        *extra,
    ]


def test_cli_apply_prints_applied_and_backup(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(tmp_path, "fragment.toml", "[system]\nECUT = 10\n")

    assert main(_apply_args(target, fragment)) == 0
    captured = capsys.readouterr()

    backup = tmp_path / "ares.toml.bak"
    assert captured.out == f"applied: {target.resolve()}\nbackup: {backup.resolve()}\n"
    assert captured.err == ""
    assert backup.read_text(encoding="utf-8") == TARGET_TEXT
    assert "[SYS]\nECUT = 10\n" in target.read_text(encoding="utf-8")


def test_cli_apply_dry_run_outputs_diff_without_writing(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    before = target.read_bytes()
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    assert main(_apply_args(target, fragment, "--replace", "--dry-run")) == 0
    captured = capsys.readouterr()

    assert captured.out.startswith("--- ")
    assert "KMODE = 1" in captured.out
    assert target.read_bytes() == before
    assert not (tmp_path / "ares.toml.bak").exists()
    assert captured.err == ""


def test_cli_apply_no_changes_is_reported(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )
    assert main(_apply_args(target, fragment, "--replace")) == 0
    capsys.readouterr()

    assert main(_apply_args(target, fragment, "--replace")) == 0
    captured = capsys.readouterr()

    assert captured.out == f"no changes: {target.resolve()}\n"
    assert captured.err == ""
    assert sorted(path.name for path in tmp_path.glob("*.bak*")) == ["ares.toml.bak"]


def test_cli_apply_existing_section_requires_replace(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    assert main(_apply_args(target, fragment)) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "already exists" in captured.err
    assert target.read_text(encoding="utf-8") == TARGET_TEXT


def test_cli_apply_unknown_warning_to_stderr(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[system]\nunknown_option = 1\n",
    )

    assert main(_apply_args(target, fragment)) == 0
    captured = capsys.readouterr()

    assert captured.out.startswith("applied: ")
    assert "unknown fragment field 'system.unknown_option'" in captured.err


def test_cli_apply_missing_file_is_io_error(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(tmp_path, "fragment.toml", "[SYS]\nECUT = 10\n")

    assert main(_apply_args(tmp_path / "missing.toml", fragment)) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "cannot read configuration file" in captured.err

    assert main(_apply_args(target, tmp_path / "missing.toml")) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""


def test_cli_apply_rejects_complex_fragment(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[CTRL]\nSTATS = { timing = 0 }\n",
    )

    assert main(_apply_args(target, fragment)) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "nested" in captured.err
    assert target.read_text(encoding="utf-8") == TARGET_TEXT


def test_cli_apply_requires_target_and_fragment(tmp_path, capsys):
    target = _write(tmp_path, "ares.toml", TARGET_TEXT)

    assert main(["config", "apply", "--target", str(target)]) == EXIT_USAGE
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "required" in captured.err
