"""CLI tests for bands plot and dos plot."""

from __future__ import annotations

import importlib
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
SI_RUN = FIXTURES / "pdos_si_gamma"
SPIN_RUN = FIXTURES / "pdos_o2_spin"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def _copy_run(source: Path, tmp_path: Path, name: str = "run") -> Path:
    target = tmp_path / name
    shutil.copytree(source, target)
    return target


def test_bands_plot_default_output(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["bands", "plot", "--dir", str(BANDS_SI_RUN)]) == 0
    captured = capsys.readouterr()

    assert captured.out == ""
    _assert_png(tmp_path / "bands.png")


def test_bands_plot_eigen_fallback(tmp_path, capsys):
    output = tmp_path / "eigen.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(SCF_RUN),
                "-o",
                str(output),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    _assert_png(output)


def test_bands_plot_spin_schema_2(tmp_path, capsys):
    output = tmp_path / "spin.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_O2_RUN),
                "--output",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(output)


def test_bands_plot_energy_window(tmp_path, capsys):
    output = tmp_path / "bands_window.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "--energy-window",
                "-5",
                "5",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    _assert_png(output)


def test_bands_plot_energy_window_invalid(tmp_path, capsys):
    output = tmp_path / "bands_window.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "--energy-window",
                "5",
                "-5",
                "-o",
                str(output),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert not output.exists()


def test_bands_plot_uses_report_scalar_fermi(tmp_path, monkeypatch):
    cli_module = importlib.import_module("ares_tools.cli.commands.results")
    captured = {}

    def fake_plot_bands(data, output, **kwargs):
        captured["fermi_energy_ha"] = kwargs["fermi_energy_ha"]
        return Path(output)

    monkeypatch.setattr(cli_module, "plot_bands", fake_plot_bands)
    output = tmp_path / "bands.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_O2_RUN),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    assert captured["fermi_energy_ha"] == pytest.approx(-0.2887704956510988)


def test_dos_plot_default_output(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["dos", "plot", "--dir", str(SPIN_RUN)]) == 0
    captured = capsys.readouterr()

    assert captured.out == ""
    _assert_png(tmp_path / "dos.png")


def test_dos_plot_pdos_and_energy_window(tmp_path, capsys):
    output = tmp_path / "pdos.png"

    assert (
        main(
            [
                "dos",
                "plot",
                "--dir",
                str(SPIN_RUN),
                "--kind",
                "pdos",
                "--energy-window",
                "-2",
                "5",
                "--energy-unit",
                "ev",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(output)


def test_plot_output_without_suffix_gets_png(tmp_path, capsys):
    output = tmp_path / "bands"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(tmp_path / "bands.png")


def test_dos_plot_energy_window_usage_errors(tmp_path, capsys):
    output = tmp_path / "dos.png"

    assert (
        main(
            [
                "dos",
                "plot",
                "--dir",
                str(SI_RUN),
                "--energy-unit",
                "ev",
                "-o",
                str(output),
            ]
        )
        == EXIT_USAGE
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert not output.exists()


def test_dos_plot_energy_window_defaults_to_ev(tmp_path, capsys):
    output = tmp_path / "dos.png"

    assert (
        main(
            [
                "dos",
                "plot",
                "--dir",
                str(SI_RUN),
                "--energy-window",
                "-1",
                "1",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    _assert_png(output)


def test_dos_plot_empty_energy_window_is_input_error(tmp_path, capsys):
    output = tmp_path / "dos.png"

    assert (
        main(
            [
                "dos",
                "plot",
                "--dir",
                str(SI_RUN),
                "--energy-window",
                "100",
                "200",
                "--energy-unit",
                "ev",
                "-o",
                str(output),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert not output.exists()


def test_plot_existing_output_requires_force(tmp_path, capsys):
    output = tmp_path / "bands.png"
    output.write_bytes(b"old")

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                str(output),
            ]
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "already exists" in captured.err
    assert output.read_bytes() == b"old"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                str(output),
                "--force",
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(output)


def test_plot_invalid_output_format(tmp_path, capsys):
    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                str(tmp_path / "bands.txt"),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "unsupported image format" in captured.err


def test_plot_dash_output_is_usage_error(tmp_path, capsys):
    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                "-",
            ]
        )
        == EXIT_USAGE
    )
    captured = capsys.readouterr()

    assert captured.out == ""


def test_plot_refuses_to_overwrite_the_selected_input_artifact(tmp_path, capsys):
    run = _copy_run(BANDS_SI_RUN, tmp_path)
    input_path = run / "ares.bands.dat"
    output = run / "output.png"
    output.symlink_to(input_path)
    before = input_path.read_bytes()

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(run),
                "-o",
                str(output),
                "--force",
            ]
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "refusing to overwrite" in captured.err
    assert input_path.read_bytes() == before


def test_bands_plot_missing_artifact_is_an_artifact_error(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control]\n", encoding="utf-8")
    (run / "ares.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "calculation": "scf",
                "status": "completed",
                "summary": {"converged": True},
                "artifacts": [],
            }
        ),
        encoding="utf-8",
    )

    assert main(["bands", "plot", "--dir", str(run)]) == EXIT_ARTIFACT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "no available bands or eigen artifact" in captured.err


def test_bands_plot_uses_canonical_file_when_report_is_missing(tmp_path):
    run = _copy_run(BANDS_SI_RUN, tmp_path)
    (run / "ares.json").unlink()
    output = tmp_path / "bands.png"

    assert main(["bands", "plot", "--dir", str(run), "-o", str(output)]) == 0

    _assert_png(output)


def test_dos_plot_uses_canonical_file_when_report_is_missing(tmp_path):
    run = _copy_run(SI_RUN, tmp_path)
    (run / "ares.json").unlink()
    output = tmp_path / "dos.png"

    assert main(["dos", "plot", "--dir", str(run), "-o", str(output)]) == 0

    _assert_png(output)


def test_bands_plot_explicit_file_without_config(tmp_path):
    output = tmp_path / "bands.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(tmp_path),
                "--file",
                str(BANDS_SI_RUN / "ares.bands.dat"),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    _assert_png(output)


def test_plot_show_headless_does_not_wait(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    output = tmp_path / "bands.png"

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_SI_RUN),
                "-o",
                str(output),
                "--show",
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(output)


def test_subprocess_non_tty_plot(tmp_path):
    output = tmp_path / "bands.png"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ares_tools",
            "bands",
            "plot",
            "--dir",
            str(BANDS_SI_RUN),
            "-o",
            str(output),
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert output.is_file()


def test_multi_kind_output_directory_allows_dotted_dir_name(tmp_path):
    output_dir = tmp_path / "out.v1"
    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_SI_RUN),
                "--kind",
                "bands",
                "--kind",
                "eigen",
                "-o",
                str(output_dir),
            ]
        )
        == 0
    )
    assert output_dir.is_dir()
    assert list(output_dir.glob("*.csv"))
