"""CLI tests for ares-pao text result extraction and plotting."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, EXIT_USAGE

FIXTURES = Path(__file__).parent / "fixtures"
PAO_FIXTURES = FIXTURES / "pao"
BANDS = FIXTURES / "ares_runs" / "bands_si_gamma" / "ares.bands.dat"
EIGEN = FIXTURES / "ares_runs" / "bands_si_gamma" / "ares.eigen.dat"
EPS = PAO_FIXTURES / "workflow.pao.eps.dat"
SIGMA = PAO_FIXTURES / "workflow.pao.sigma.dat"
JDOS = PAO_FIXTURES / "workflow.pao.jdos.dat"
DOS = PAO_FIXTURES / "workflow.pao.dos.dat"
PDOS = PAO_FIXTURES / "workflow.pao.pdos.dat"
TRANSPORT = PAO_FIXTURES / "workflow.pao.transport.dat"
MANIFEST = PAO_FIXTURES / "workflow.pao.pdos.columns.tsv"

NEW_PLOT_FIXTURES = [
    ("pdos", "workflow.pao.pdos.dat", ()),
    ("sigma", "workflow.pao.sigma.dat", ("--component", "xx", "--part", "real")),
    ("derived", "workflow.pao.derived.dat", ()),
    ("jdos", "workflow.pao.jdos.dat", ()),
    ("emissivity", "workflow.pao.emissivity.dat", ()),
    ("emist", "workflow.pao.emist.dat", ()),
    ("transport", "workflow.pao.transport.dat", ()),
    ("sigma-dc", "workflow.pao.sigma_dc.dat", ("--column", "sigma_yy")),
    ("hall", "workflow.pao.hall.dat", ("--column", "ahc_xy")),
    ("nernst", "workflow.pao.nernst.dat", ("--column", "n_xyz")),
    ("mobility", "workflow.pao.mobility.dat", ("--column", "mobility_zz")),
    ("pbands", "workflow.pao.pbands.dat", ()),
    ("bocc", "workflow.pao.bocc.dat", ()),
    ("berry", "workflow.pao.berry.dat", ()),
    ("chern", "workflow.pao.chern.dat", ()),
    ("wilson", "workflow.pao.wilson.dat", ()),
    ("weyl", "workflow.pao.weyl.dat", ()),
    ("hall-ac", "workflow.pao.hall.ac.dat", ()),
    ("polarization", "workflow.pao.polarization.dat", ()),
]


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


def test_pao_extract_dat(capsys):
    assert main(["pao", "extract", "--file", str(TRANSPORT), "--format", "dat"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert "temperature_k mu_ev sigma_xx" in captured.out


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


def test_pao_plot_bands_eigen(tmp_path):
    output = tmp_path / "pao_eigen.png"
    assert main(["pao", "plot", "--file", str(EIGEN), "-o", str(output)]) == 0
    _assert_png(output)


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


def test_pao_plot_optical_y_scale(tmp_path, capsys):
    for name, options in (
        ("symlog", ("--yscale", "symlog", "--linthresh", "0.05")),
        ("log", ("--yscale", "log")),
    ):
        output = tmp_path / f"pao_eps_{name}.png"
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
                    *options,
                    "-o",
                    str(output),
                ]
            )
            == 0
        )
        _assert_png(output)

    output = tmp_path / "pao_sigma_symlog.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(SIGMA),
                "--kind",
                "sigma",
                "--component",
                "xx",
                "--yscale",
                "symlog",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    _assert_png(output)
    assert capsys.readouterr().err == ""


def test_pao_plot_y_scale_rejects_non_optical_kind(tmp_path):
    output = tmp_path / "pao_jdos.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(JDOS),
                "--kind",
                "jdos",
                "--yscale",
                "symlog",
                "-o",
                str(output),
            ]
        )
        == EXIT_USAGE
    )


def test_pao_plot_linthresh_requires_symlog(tmp_path):
    output = tmp_path / "pao_eps.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(EPS),
                "--kind",
                "eps",
                "--linthresh",
                "0.1",
                "-o",
                str(output),
            ]
        )
        == EXIT_USAGE
    )


def test_pao_plot_unsupported_kind(tmp_path):
    assert main(["pao", "plot", "--file", str(MANIFEST)]) == EXIT_INPUT


@pytest.mark.parametrize(("kind", "filename", "options"), NEW_PLOT_FIXTURES)
def test_pao_plot_each_result_kind(tmp_path, kind, filename, options):
    output = tmp_path / f"{kind}.png"
    argv = [
        "pao",
        "plot",
        "--file",
        str(PAO_FIXTURES / filename),
        "--kind",
        kind,
        *options,
        "-o",
        str(output),
    ]

    assert main(argv) == 0
    _assert_png(output)


@pytest.mark.parametrize(
    "filename", ["workflow.pao.cond_xx_up.dat", "workflow.pao.linresp.dos.dat"]
)
def test_pao_plot_detects_parameterized_file(tmp_path, filename):
    output = tmp_path / f"{filename}.png"
    assert main(["pao", "plot", "--file", str(PAO_FIXTURES / filename), "-o", str(output)]) == 0
    _assert_png(output)


def test_pao_plot_parameterized_kind_uses_input_configuration(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n\n'
        "[system]\nnspin = 1\n\n"
        "[pao]\n"
        "pao_conductivity = true\n"
        "pao_conductivity_components = [[0, 0]]\n"
        "pao_topology = true\n"
        'pao_topology_mode = "linear_response"\n'
        'pao_linear_response_kind = "shc"\n'
        "pao_linear_response_components = [[0, 0, 0]]\n",
        encoding="utf-8",
    )
    shutil.copy(PAO_FIXTURES / "workflow.pao.cond_xx_up.dat", run / "workflow.pao.cond_xx_0.dat")
    shutil.copy(
        PAO_FIXTURES / "workflow.pao.linresp.dos.dat",
        run / "workflow.pao.linresp.SHC_EVEN_xxx.dat",
    )
    cond_output = tmp_path / "cond.png"
    linresp_output = tmp_path / "linresp.png"

    assert (
        main(
            [
                "pao",
                "plot",
                "--dir",
                str(run),
                "--kind",
                "cond",
                "-o",
                str(cond_output),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "pao",
                "plot",
                "--dir",
                str(run),
                "--kind",
                "linresp",
                "--label",
                "SHC_EVEN_xxx",
                "-o",
                str(linresp_output),
            ]
        )
        == 0
    )
    _assert_png(cond_output)
    _assert_png(linresp_output)


def test_pao_plot_grid_slice(tmp_path):
    output = tmp_path / "slice.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(PAO_FIXTURES / "workflow.pao.sigma_dc.dat"),
                "--kind",
                "sigma-dc",
                "--temperature",
                "300",
                "--column",
                "sigma_xx",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    _assert_png(output)


def test_pao_extract_file_kind_mismatch_is_input_error():
    assert main(["pao", "extract", "--file", str(EPS), "--kind", "dos"]) == EXIT_INPUT


def test_pao_plot_energy_window_and_diagonal_only(tmp_path):
    out_eps = tmp_path / "eps_diag.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(EPS),
                "--component",
                "all",
                "--diagonal-only",
                "--figsize",
                "7",
                "5",
                "--dpi",
                "150",
                "--title",
                "PAO eps",
                "-o",
                str(out_eps),
            ]
        )
        == 0
    )
    _assert_png(out_eps)

    out_bands = tmp_path / "bands_win.png"
    assert (
        main(
            [
                "pao",
                "plot",
                "--file",
                str(BANDS),
                "--kind",
                "bands",
                "--energy-window",
                "-2",
                "2",
                "-o",
                str(out_bands),
            ]
        )
        == 0
    )
    _assert_png(out_bands)
