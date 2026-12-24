"""CLI tests for bands extract."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, EXIT_IO, EXIT_USAGE

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF_RUN = FIXTURES / "scf_si_gamma"
BANDS_SI_RUN = FIXTURES / "bands_si_gamma"
BANDS_O2_RUN = FIXTURES / "bands_o2_spin"


def _copy_run(source: Path, tmp_path: Path, name: str = "run") -> Path:
    target = tmp_path / name
    shutil.copytree(source, target)
    return target


def test_default_eigen_when_report_has_only_eigen(capsys):
    assert main(["bands", "extract", "--dir", str(SCF_RUN), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "eigen"
    assert payload["metadata"]["source_format"] == "eigen"
    assert len(payload["rows"]) == 8


def test_default_bands_precedes_eigen(capsys):
    assert main(["bands", "extract", "--dir", str(BANDS_SI_RUN), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "bands"
    assert payload["metadata"]["source_schema"] == 1
    assert len(payload["rows"]) == 72


def test_default_bands_for_spin_schema_2(capsys):
    assert main(["bands", "extract", "--dir", str(BANDS_O2_RUN), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "bands"
    assert payload["metadata"]["source_schema"] == 2
    assert payload["metadata"]["spin_channels"] == [1, 2]
    assert len(payload["rows"]) == 216


def test_explicit_file_overrides_default(capsys):
    eigen = BANDS_SI_RUN / "ares.eigen.dat"
    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_SI_RUN),
                "--file",
                str(eigen),
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "eigen"
    assert len(payload["rows"]) == 72


def test_explicit_file_is_relative_to_current_directory(tmp_path, monkeypatch, capsys):
    run = _copy_run(BANDS_SI_RUN, tmp_path)
    monkeypatch.chdir(run)

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(run),
                "--file",
                "ares.eigen.dat",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert json.loads(captured.out)["kind"] == "eigen"


def test_filters_are_combined(capsys):
    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_O2_RUN),
                "--spin",
                "up",
                "--band-range",
                "1",
                "2",
                "--energy-window",
                "-40",
                "-30",
                "--energy-unit",
                "ev",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert captured.err == ""
    assert len(payload["rows"]) == 9
    assert {(row[5], row[8]) for row in payload["rows"]} == {(1, 1)}


def test_filter_with_no_rows_returns_input_exit_code(capsys):
    assert main(["bands", "extract", "--dir", str(SCF_RUN), "--spin", "down"]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "no rows match" in captured.err


@pytest.mark.parametrize(
    ("args", "exit_code"),
    [
        (["--energy-window", "-1", "1"], EXIT_USAGE),
        (["--energy-unit", "ev"], EXIT_USAGE),
        (["--band-range", "0", "1"], EXIT_INPUT),
        (["--band-range", "3", "2"], EXIT_INPUT),
        (["--energy-window", "-1", "1", "--energy-unit", "ry"], EXIT_USAGE),
    ],
)
def test_invalid_filter_options(args, exit_code, capsys):
    assert main(["bands", "extract", "--dir", str(SCF_RUN), *args]) == exit_code
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err


def test_default_csv_to_stdout(capsys):
    assert main(["bands", "extract", "--dir", str(BANDS_SI_RUN)]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.startswith("# schema=1\n# kind=bands\n")
    assert "\nk_index,path_coordinate," in captured.out


def test_bands_fall_back_to_eigen_when_declared_bands_file_is_missing(tmp_path, capsys):
    run = _copy_run(BANDS_SI_RUN, tmp_path)
    (run / "ares.bands.dat").unlink()

    assert main(["bands", "extract", "--dir", str(run), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert json.loads(captured.out)["kind"] == "eigen"


def test_default_selection_does_not_scan_for_unlisted_bands(tmp_path, capsys):
    run = _copy_run(SCF_RUN, tmp_path)
    (run / "ares.bands.dat").write_text("not declared\n", encoding="utf-8")

    assert main(["bands", "extract", "--dir", str(run), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert json.loads(captured.out)["kind"] == "eigen"


def test_no_available_artifact_is_an_artifact_error(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control]\n", encoding="utf-8")
    report = {
        "schema": 1,
        "calculation": "bands",
        "status": "completed",
        "summary": {"converged": None},
        "artifacts": [],
    }
    (run / "ares.json").write_text(json.dumps(report), encoding="utf-8")

    assert main(["bands", "extract", "--dir", str(run)]) == EXIT_ARTIFACT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "no available bands or eigen artifact" in captured.err


def test_missing_explicit_file_is_an_artifact_error(tmp_path, capsys):
    missing = tmp_path / "missing.dat"

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_SI_RUN),
                "--file",
                str(missing),
            ]
        )
        == EXIT_ARTIFACT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "not found" in captured.err


def test_unsupported_explicit_file_is_an_artifact_error(tmp_path, capsys):
    path = tmp_path / "bad.dat"
    path.write_text("# not an ARES table\n", encoding="utf-8")

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_SI_RUN),
                "--file",
                str(path),
            ]
        )
        == EXIT_ARTIFACT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "unsupported ARES bands/eigen file" in captured.err


def test_output_file_and_overwrite_rules(tmp_path, capsys):
    output = tmp_path / "out.json"

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(SCF_RUN),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    first = capsys.readouterr()
    assert first.out == ""
    assert first.err == ""
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["kind"] == "eigen"
    assert len(payload["rows"]) == 8

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(SCF_RUN),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == EXIT_IO
    )
    second = capsys.readouterr()
    assert second.out == ""
    assert "already exists" in second.err
    assert json.loads(output.read_text(encoding="utf-8"))["rows"] == payload["rows"]

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(SCF_RUN),
                "--format",
                "json",
                "--band-range",
                "1",
                "1",
                "-o",
                str(output),
                "--force",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert len(json.loads(output.read_text(encoding="utf-8"))["rows"]) == 1


def test_refuses_to_overwrite_the_selected_input_artifact(tmp_path, capsys):
    run = _copy_run(BANDS_SI_RUN, tmp_path)
    input_path = run / "ares.bands.dat"
    before = input_path.read_bytes()

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(run),
                "--file",
                str(input_path),
                "--format",
                "json",
                "-o",
                str(input_path),
                "--force",
            ]
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "refusing to overwrite" in captured.err
    assert input_path.read_bytes() == before


def test_subprocess_non_tty_does_not_wait():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ares_tools",
            "bands",
            "extract",
            "--dir",
            str(BANDS_SI_RUN),
            "--format",
            "json",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert result.stderr == ""
    assert json.loads(result.stdout)["kind"] == "bands"
