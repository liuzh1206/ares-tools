"""CLI tests for ares-pao text result extraction and plotting."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, EXIT_USAGE

FIXTURES = Path(__file__).parent / "fixtures"
PAO_FIXTURES = FIXTURES / "pao"
BANDS = FIXTURES / "ares_runs" / "bands_si_gamma" / "ares.bands.dat"
EPS = PAO_FIXTURES / "workflow.pao.eps.dat"
DOS = PAO_FIXTURES / "workflow.pao.dos.dat"
PDOS = PAO_FIXTURES / "workflow.pao.pdos.dat"
TRANSPORT = PAO_FIXTURES / "workflow.pao.transport.dat"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_pao_extract_generic_table(capsys):
    assert main(["pao", "extract", "--file", str(TRANSPORT), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "pao-transport"
    assert len(payload["columns"]) == 14
    assert len(payload["rows"]) == 1


def test_pao_extract_eps_and_pdos(capsys):
    assert main(["pao", "extract", "--file", str(EPS), "--format", "json"]) == 0
    eps = json.loads(capsys.readouterr().out)
    assert eps["kind"] == "pao-eps"
    assert len(eps["rows"]) == 20

    assert main(["pao", "extract", "--file", str(PDOS), "--format", "json"]) == 0
    pdos = json.loads(capsys.readouterr().out)
    assert pdos["kind"] == "pao-pdos"
    assert len(pdos["metadata"]["channels"]) == 8


def test_pao_extract_canonical_file_from_config(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    shutil.copy(EPS, run / "workflow.pao.eps.dat")
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n',
        encoding="utf-8",
    )

    assert (
        main(
            [
                "pao",
                "extract",
                "--dir",
                str(run),
                "--kind",
                "eps",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.err == ""
    assert json.loads(captured.out)["kind"] == "pao-eps"


def test_pao_extract_requires_kind_without_file(tmp_path):
    run = tmp_path / "run"
    run.mkdir()

    assert main(["pao", "extract", "--dir", str(run)]) == EXIT_USAGE


def test_pao_extract_missing_artifact(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n',
        encoding="utf-8",
    )

    assert main(["pao", "extract", "--dir", str(run), "--kind", "eps"]) == EXIT_ARTIFACT


def test_pao_plot_bands(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["pao", "plot", "--file", str(BANDS)]) == 0
    assert capsys.readouterr().out == ""
    _assert_png(tmp_path / "pao_bands.png")


def test_pao_plot_dos_and_eps(tmp_path, capsys):
    dos_output = tmp_path / "pao_dos.png"
    eps_output = tmp_path / "pao_eps_xx.png"
    assert main(["pao", "plot", "--file", str(DOS), "-o", str(dos_output)]) == 0
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(EPS),
                "--kind",
                "eps",
                "--component",
                "xx",
                "--part",
                "real",
                "-o",
                str(eps_output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(dos_output)
    _assert_png(eps_output)


def test_pao_plot_unsupported_kind(tmp_path):
    assert main(["pao", "plot", "--file", str(TRANSPORT)]) == EXIT_INPUT
