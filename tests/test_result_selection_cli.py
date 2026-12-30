"""CLI tests for multiple result kinds and input-derived result selection."""

from __future__ import annotations

import shutil
from pathlib import Path

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_IO, EXIT_USAGE

FIXTURES = Path(__file__).parent / "fixtures"
BANDS_RUN = FIXTURES / "ares_runs" / "bands_si_gamma"
BANDS_SPIN_RUN = FIXTURES / "ares_runs" / "bands_o2_spin"
PDOS_RUN = FIXTURES / "ares_runs" / "pdos_si_gamma"
EPC_RUN = FIXTURES / "epc"
PAO_FIXTURES = FIXTURES / "pao"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def _make_pao_run(tmp_path: Path) -> Path:
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    for name in (
        "workflow.pao.eps.dat",
        "workflow.pao.sigma.dat",
        "workflow.pao.derived.dat",
        "workflow.pao.jdos.dat",
        "workflow.pao.dos.dat",
    ):
        shutil.copy(PAO_FIXTURES / name, run / name)
    return run


def test_bands_multi_extract_to_directory(tmp_path, capsys):
    output = tmp_path / "out"

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_RUN),
                "--kind",
                "bands",
                "--kind",
                "eigen",
                "--format",
                "csv",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (output / "ares.arestools.band.csv").is_file()
    assert (output / "ares.arestools.eigen.csv").is_file()


def test_bands_multi_extract_splits_spin_dat(tmp_path, capsys):
    output = tmp_path / "out"

    assert (
        main(
            [
                "bands",
                "extract",
                "--dir",
                str(BANDS_SPIN_RUN),
                "--kind",
                "bands",
                "--kind",
                "eigen",
                "--format",
                "dat",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    for slug in ("band", "eigen"):
        assert (output / f"ares.arestools.{slug}.up.dat").is_file()
        assert (output / f"ares.arestools.{slug}.down.dat").is_file()
        assert not (output / f"ares.arestools.{slug}.dat").exists()


def test_dos_multi_extract_to_directory(tmp_path, capsys):
    output = tmp_path / "out"

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(PDOS_RUN),
                "--kind",
                "total",
                "--kind",
                "pdos",
                "--format",
                "csv",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (output / "ares.arestools.dos.csv").is_file()
    assert (output / "ares.arestools.pdos.csv").is_file()


def test_dos_multi_plot_uses_kind_default_names(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "plots"

    assert (
        main(
            [
                "dos",
                "plot",
                "--dir",
                str(PDOS_RUN),
                "--kind",
                "total",
                "--kind",
                "pdos",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    _assert_png(output / "dos.png")
    _assert_png(output / "pdos.png")


def test_bands_multi_plot_defaults_in_current_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "bands",
                "plot",
                "--dir",
                str(BANDS_RUN),
                "--kind",
                "bands",
                "--kind",
                "eigen",
            ]
        )
        == 0
    )
    capsys.readouterr()

    _assert_png(tmp_path / "bands.png")
    _assert_png(tmp_path / "eigen.png")


def test_pao_multi_extract_to_directory(tmp_path, capsys):
    run = _make_pao_run(tmp_path)
    output = tmp_path / "out"

    assert (
        main(
            [
                "pao",
                "extract",
                "--dir",
                str(run),
                "--kind",
                "eps",
                "--kind",
                "sigma",
                "--format",
                "csv",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (output / "workflow.arestools.pao_eps.csv").is_file()
    assert (output / "workflow.arestools.pao_sigma.csv").is_file()


def test_pao_multi_plot_uses_default_names(tmp_path, monkeypatch, capsys):
    run = _make_pao_run(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["pao", "plot", "--dir", str(run), "--kind", "eps", "--kind", "dos"]) == 0
    capsys.readouterr()

    _assert_png(tmp_path / "pao_eps.png")
    _assert_png(tmp_path / "pao_dos.png")


def test_pao_kinds_derived_from_input_configuration(tmp_path, capsys):
    run = _make_pao_run(tmp_path)
    output = tmp_path / "out"

    assert (
        main(
            [
                "pao",
                "extract",
                "--dir",
                str(run),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    for kind in ("eps", "sigma", "derived", "jdos"):
        assert (output / f"workflow.arestools.pao_{kind}.json").is_file()


def test_epc_multi_extract_to_directory(tmp_path, capsys):
    output = tmp_path / "out"

    assert (
        main(
            [
                "epc",
                "extract",
                "--dir",
                str(EPC_RUN),
                "--kind",
                "alpha2f",
                "--kind",
                "total-lambda",
                "--format",
                "csv",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (output / "epc_alpha2f.csv").is_file()
    assert (output / "epc_total_lambda.csv").is_file()


def test_epc_multi_plot_defaults_in_current_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "epc",
                "plot",
                "--dir",
                str(EPC_RUN),
                "--kind",
                "alpha2f",
                "--kind",
                "total-lambda",
            ]
        )
        == 0
    )
    capsys.readouterr()

    _assert_png(tmp_path / "epc_alpha2f.png")
    _assert_png(tmp_path / "epc_total_lambda.png")


def test_epc_kinds_derived_from_control_input(tmp_path, capsys):
    control = tmp_path / "phonon.in"
    control.write_text(
        'calcType = "phonon"\n'
        'calcRun = "postprocess"\n'
        "calcPhononSpectrum = true\n"
        "calcPhononDos = false\n"
        "calcPhononThermal = false\n",
        encoding="utf-8",
    )
    output = tmp_path / "out"

    assert (
        main(
            [
                "epc",
                "extract",
                "--dir",
                str(EPC_RUN),
                "--config",
                str(control),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (output / "epc_phonon_spectrum.json").is_file()
    assert (output / "epc_phonon_spectrum_connected.json").is_file()


def test_epc_preprocess_input_has_no_derived_kinds(tmp_path):
    control = tmp_path / "phonon.in"
    control.write_text(
        'calcType = "phonon"\ncalcRun = "preprocess"\ncalcPhononSpectrum = true\n',
        encoding="utf-8",
    )

    assert main(["epc", "extract", "--dir", str(EPC_RUN), "--config", str(control)]) == EXIT_USAGE


def test_file_and_multiple_kinds_is_usage_error(tmp_path):
    run = _make_pao_run(tmp_path)
    source = run / "workflow.pao.eps.dat"

    assert (
        main(
            [
                "pao",
                "extract",
                "--file",
                str(source),
                "--kind",
                "eps",
                "--kind",
                "sigma",
            ]
        )
        == EXIT_USAGE
    )


def test_multi_kind_output_file_is_usage_error(tmp_path):
    run = _make_pao_run(tmp_path)

    assert (
        main(
            [
                "pao",
                "extract",
                "--dir",
                str(run),
                "--kind",
                "eps",
                "--kind",
                "sigma",
                "-o",
                str(tmp_path / "out.csv"),
            ]
        )
        == EXIT_USAGE
    )


def test_multi_kind_stdout_is_usage_error(tmp_path):
    run = _make_pao_run(tmp_path)

    assert (
        main(
            [
                "pao",
                "extract",
                "--dir",
                str(run),
                "--kind",
                "eps",
                "--kind",
                "sigma",
                "-o",
                "-",
            ]
        )
        == EXIT_USAGE
    )


def test_multi_kind_requires_force_for_existing_default_file(tmp_path):
    output = tmp_path / "out"
    output.mkdir()
    existing = output / "ares.arestools.band.csv"
    existing.write_text("old", encoding="utf-8")

    command = [
        "bands",
        "extract",
        "--dir",
        str(BANDS_RUN),
        "--kind",
        "bands",
        "--kind",
        "eigen",
        "--format",
        "csv",
        "-o",
        str(output),
    ]
    assert main(command) == EXIT_IO
    assert existing.read_text(encoding="utf-8") == "old"
    assert main([*command, "--force"]) == 0
    assert existing.read_text(encoding="utf-8") != "old"
