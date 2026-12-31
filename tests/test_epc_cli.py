"""CLI tests for ARES-EPC result extraction and plotting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_USAGE

EPC_FIXTURES = Path(__file__).parent / "fixtures" / "epc"
ALPHA2F = EPC_FIXTURES / "elph_alpha2f.dat"
TOTAL_LAMBDA = EPC_FIXTURES / "elph_total_lambda.yaml"
PAO_SAMPLE = Path(__file__).parent / "fixtures" / "pao" / "workflow.pao.transport.dat"

NEW_PLOT_FIXTURES = [
    ("phonon-spectrum-connected", "phonon_spectrum_connected.dat"),
    ("phonon-dos-projected", "phonon_dos_projected.dat"),
    ("total-lambda", "elph_total_lambda.yaml"),
    ("mode-coupling", "elph_phonon_mode_coupling.dat"),
    ("electron-self-energy", "elph_electron_self_energy.dat"),
    ("sc-mad", "sc_mad_tc.yaml"),
    ("sc-mcmillan", "sc_mcmillan_tc.yaml"),
    ("sc-eliashberg", "sc_eliashberg_tc.yaml"),
    ("sc-eliashberg-search", "sc_eliashberg_tc_search.dat"),
    ("sc-eliashberg-gap", "sc_eliashberg_gap_t.dat"),
]


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_epc_extract_alpha2f_json(capsys):
    assert main(["epc", "extract", "--file", str(ALPHA2F), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "elph_alpha2f"
    assert len(payload["rows"]) == 3010


def test_epc_extract_dat(capsys):
    assert main(["epc", "extract", "--file", str(ALPHA2F), "--format", "dat"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert "broadening_ev omega_thz alpha2f lambda_cum" in captured.out


def test_epc_extract_fixed_file_from_dir(tmp_path, capsys):
    (tmp_path / "elph_total_lambda.yaml").write_text(
        TOTAL_LAMBDA.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    assert (
        main(
            [
                "epc",
                "extract",
                "--dir",
                str(tmp_path),
                "--kind",
                "total-lambda",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.err == ""
    assert json.loads(captured.out)["kind"] == "elph_total_lambda"


def test_epc_extract_requires_kind_without_file(tmp_path):
    assert main(["epc", "extract", "--dir", str(tmp_path)]) == EXIT_USAGE


def test_epc_extract_missing_fixed_file(tmp_path):
    assert main(["epc", "extract", "--dir", str(tmp_path), "--kind", "alpha2f"]) == EXIT_ARTIFACT


def test_epc_plot_alpha2f(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["epc", "plot", "--file", str(ALPHA2F)]) == 0
    assert capsys.readouterr().out == ""
    _assert_png(tmp_path / "epc_alpha2f.png")


def test_epc_plot_detects_sc_tc_from_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["epc", "plot", "--file", str(EPC_FIXTURES / "sc_mad_tc.yaml")]) == 0
    assert capsys.readouterr().out == ""
    _assert_png(tmp_path / "epc_sc_mad.png")


def test_epc_plot_phonon_and_thermal_from_dir(tmp_path, capsys):
    spectrum_output = tmp_path / "spectrum.png"
    dos_output = tmp_path / "dos.png"
    thermal_output = tmp_path / "thermal.png"
    assert (
        main(
            [
                "epc",
                "plot",
                "--dir",
                str(EPC_FIXTURES),
                "--kind",
                "phonon-spectrum",
                "-o",
                str(spectrum_output),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "epc",
                "plot",
                "--dir",
                str(EPC_FIXTURES),
                "--kind",
                "phonon-dos",
                "-o",
                str(dos_output),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "epc",
                "plot",
                "--dir",
                str(EPC_FIXTURES),
                "--kind",
                "phonon-thermal",
                "-o",
                str(thermal_output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(spectrum_output)
    _assert_png(dos_output)
    _assert_png(thermal_output)


def test_epc_plot_unsupported_kind(tmp_path):
    assert main(["epc", "plot", "--file", str(PAO_SAMPLE)]) == EXIT_ARTIFACT


@pytest.mark.parametrize(("kind", "filename"), NEW_PLOT_FIXTURES)
def test_epc_plot_each_result_kind(tmp_path, kind, filename):
    output = tmp_path / f"{kind}.png"
    assert (
        main(
            [
                "epc",
                "plot",
                "--file",
                str(EPC_FIXTURES / filename),
                "--kind",
                kind,
                "-o",
                str(output),
            ]
        )
        == 0
    )
    _assert_png(output)


def test_epc_extract_file_kind_mismatch_is_input_error():
    assert main(["epc", "extract", "--file", str(ALPHA2F), "--kind", "total-lambda"]) == 3
