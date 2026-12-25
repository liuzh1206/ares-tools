"""Tests for the public data and plotting APIs."""

from __future__ import annotations

import shutil
from pathlib import Path

import ares_tools
from ares_tools.results import bands as bands_module
from ares_tools.results import dos as dos_module
from ares_tools.results import epc as epc_module
from ares_tools.results import optics as optics_module
from ares_tools.results import pao as pao_module

ROOT = Path(__file__).parent / "fixtures"
BANDS = ROOT / "ares_runs" / "bands_si_gamma" / "ares.bands.dat"
DOS = ROOT / "ares_runs" / "pdos_si_gamma" / "ares.dos.dat"
OPTICS = ROOT / "optics" / "si2.optics.dat"
PAO_EPS = ROOT / "pao" / "workflow.pao.eps.dat"
PAO_SIGMA = ROOT / "pao" / "workflow.pao.sigma.dat"
EPC_ALPHA2F = ROOT / "epc" / "elph_alpha2f.dat"
EPC_LAMBDA = ROOT / "epc" / "elph_total_lambda.yaml"


def test_top_level_data_readers_and_export():
    bands = ares_tools.read_bands(BANDS)
    assert ares_tools.read_bands is bands_module.read
    assert ares_tools.bands_to_dataset is bands_module.to_dataset
    dataset = ares_tools.bands_to_dataset(bands)
    assert ares_tools.render_dataset(dataset, "csv").startswith("# schema=1\n")

    dos = ares_tools.read_dos(DOS)
    assert ares_tools.read_dos is dos_module.read_total
    assert ares_tools.dos_to_dataset(dos).kind == "dos"
    assert ares_tools.dos_to_wide_dataset(dos).kind == "dos"

    optics = ares_tools.read_optics(OPTICS)
    assert ares_tools.read_optics is optics_module.read
    assert ares_tools.optics_to_dataset(optics).kind == "optics"

    pao_eps = ares_tools.read_pao_eps(PAO_EPS)
    assert ares_tools.read_pao_eps is pao_module.read_pao_eps
    pao_dataset = ares_tools.read_pao_dataset(PAO_SIGMA)
    assert pao_dataset.kind == "pao-sigma"
    assert ares_tools.read_pao_dataset is pao_module.read_dataset
    assert ares_tools.read_pao_table(PAO_SIGMA).kind == "pao-sigma"
    assert ares_tools.detect_pao_plot_kind(PAO_SIGMA) == "sigma"

    alpha2f = ares_tools.read_alpha2f(EPC_ALPHA2F)
    assert alpha2f.blocks
    assert ares_tools.read_alpha2f is epc_module.read_alpha2f
    assert ares_tools.detect_epc_kind(EPC_ALPHA2F) == "alpha2f"
    lambda_table = ares_tools.read_epc_table(EPC_LAMBDA)
    assert ares_tools.read_epc_table is epc_module.read_table
    assert ares_tools.read_epc_dataset(EPC_LAMBDA).kind == "elph_total_lambda"
    assert pao_eps.rows
    assert lambda_table.rows


def test_top_level_plotting_api(tmp_path):
    assert ares_tools.plot_bands(ares_tools.read_bands(BANDS), tmp_path / "bands.png").is_file()
    assert ares_tools.plot_dos(ares_tools.read_dos(DOS), tmp_path / "dos.png").is_file()
    assert ares_tools.plot_optics(ares_tools.read_optics(OPTICS), tmp_path / "optics.png").is_file()
    assert ares_tools.plot_pao_eps(
        ares_tools.read_pao_eps(PAO_EPS), tmp_path / "pao_eps.png"
    ).is_file()
    assert ares_tools.plot_pao_table(
        "sigma",
        ares_tools.read_pao_dataset(PAO_SIGMA),
        tmp_path / "pao_sigma.png",
    ).is_file()
    assert ares_tools.plot_alpha2f(
        ares_tools.read_alpha2f(EPC_ALPHA2F), tmp_path / "alpha2f.png"
    ).is_file()
    assert ares_tools.plot_epc_table(
        "total-lambda",
        ares_tools.read_epc_table(EPC_LAMBDA),
        tmp_path / "lambda.png",
    ).is_file()


def test_resolve_data_source_from_input_config(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "si"\noutdir = "."\n',
        encoding="utf-8",
    )
    shutil.copy(BANDS, run / "si.bands.dat")

    source = ares_tools.resolve_data_source(run, kinds=("bands", "eigen"))

    assert source.artifact == run / "si.bands.dat"
    assert source.prefix == "si"
    assert isinstance(ares_tools.read_bands(source.artifact), bands_module.BandData)
    assert ares_tools.PAO_KIND_ARTIFACTS["eps"] == "pao_eps"
    assert ares_tools.EPC_KIND_ARTIFACTS["alpha2f"] == "epc_alpha2f"
    assert ares_tools.EPC_FIXED_FILES["epc_alpha2f"] == "elph_alpha2f.dat"


def test_cli_parity_imports(monkeypatch):
    assert ares_tools.render_fragment(
        ares_tools.build_fragment("automatic", grid=(4, 4, 4))
    ).startswith("[KPTS]\n")
    run = ares_tools.inspect_run(ROOT / "ares_runs" / "scf_si_gamma")
    assert ares_tools.inspect_payload(run)["schema"] == 1

    monkeypatch.setattr("builtins.input", lambda prompt="": "q")
    assert ares_tools.run_menu(execute=lambda argv: 0) == 0
