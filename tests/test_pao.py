"""Tests for ares-pao text result parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.core.errors import ArtifactError
from ares_tools.results.pao import (
    PAO_ALL_PLOT_KINDS,
    PAO_KIND_ARTIFACTS,
    PAO_PARAMETERIZED_PLOT_KINDS,
    PAO_PLOT_KINDS,
    detect_kind,
    detect_plot_kind,
    parameterized_cond_targets,
    parameterized_linresp_targets,
    read_dataset,
    read_pao_eps,
)

PAO_FIXTURES = Path(__file__).parent / "fixtures" / "pao"
EPS = PAO_FIXTURES / "workflow.pao.eps.dat"
DOS = PAO_FIXTURES / "workflow.pao.dos.dat"
PDOS = PAO_FIXTURES / "workflow.pao.pdos.dat"
TRANSPORT = PAO_FIXTURES / "workflow.pao.transport.dat"
SIGMA = PAO_FIXTURES / "workflow.pao.sigma.dat"
SIGMA_DC = PAO_FIXTURES / "workflow.pao.sigma_dc.dat"
COND = PAO_FIXTURES / "workflow.pao.cond_xx_up.dat"
LINRESP = PAO_FIXTURES / "workflow.pao.linresp.dos.dat"
BANDS = Path(__file__).parent / "fixtures" / "ares_runs" / "bands_si_gamma" / "ares.bands.dat"


def test_detects_pao_result_kinds():
    assert detect_kind(EPS) == "eps"
    assert detect_kind(DOS) == "dos"
    assert detect_kind(PDOS) == "pdos"
    assert detect_kind(TRANSPORT) == "pao-transport"
    assert detect_kind(BANDS) == "bands"


def test_plot_kinds_cover_all_registered_results():
    assert set(PAO_PLOT_KINDS) == set(PAO_KIND_ARTIFACTS) - {"pdos-manifest"}
    assert set(PAO_PARAMETERIZED_PLOT_KINDS) == {"cond", "linresp"}
    assert set(PAO_ALL_PLOT_KINDS) == set(PAO_PLOT_KINDS) | set(PAO_PARAMETERIZED_PLOT_KINDS)


def test_detects_plot_kinds():
    assert detect_plot_kind(EPS) == "eps"
    assert detect_plot_kind(DOS) == "dos"
    assert detect_plot_kind(PDOS) == "pdos"
    assert detect_plot_kind(TRANSPORT) == "transport"
    assert detect_plot_kind(SIGMA) == "sigma"
    assert detect_plot_kind(SIGMA_DC) == "sigma-dc"
    assert detect_plot_kind(COND) == "cond"
    assert detect_plot_kind(LINRESP) == "linresp"


def test_parameterized_targets_follow_input_configuration(tmp_path):
    cond = parameterized_cond_targets(
        {
            "system": {"nspin": 1},
            "pao": {
                "pao_conductivity": True,
                "pao_conductivity_components": [[0, 0]],
            },
        },
        prefix="workflow",
        outdir=tmp_path,
    )
    linresp = parameterized_linresp_targets(
        {
            "pao": {
                "pao_topology": True,
                "pao_topology_mode": "linear_response",
                "pao_linear_response_kind": "shc",
                "pao_linear_response_components": [[0, 0, 0]],
            },
        },
        prefix="workflow",
        outdir=tmp_path,
    )

    assert cond == (("xx_0", tmp_path / "workflow.pao.cond_xx_0.dat"),)
    assert linresp == (("SHC_EVEN_xxx", tmp_path / "workflow.pao.linresp.SHC_EVEN_xxx.dat"),)


def test_cond_targets_use_ares_spin_index(tmp_path):
    def targets(nspin: int):
        return parameterized_cond_targets(
            {
                "system": {"nspin": nspin},
                "pao": {
                    "pao_conductivity": True,
                    "pao_conductivity_components": [[0, 0]],
                },
            },
            prefix="workflow",
            outdir=tmp_path,
        )

    assert targets(2) == (
        ("xx_0", tmp_path / "workflow.pao.cond_xx_0.dat"),
        ("xx_1", tmp_path / "workflow.pao.cond_xx_1.dat"),
    )
    assert targets(4) == (("xx_0", tmp_path / "workflow.pao.cond_xx_0.dat"),)


def test_reads_generic_pao_table():
    dataset = read_dataset(TRANSPORT)

    assert dataset.kind == "pao-transport"
    assert dataset.schema == 1
    assert len(dataset.columns) == 14
    assert len(dataset.rows) == 1
    assert dataset.metadata["temperature_k"] == "3.0000000000000000e2"


def test_reads_pao_epsilon_table():
    dataset = read_dataset(EPS)
    data = read_pao_eps(EPS)

    assert dataset.kind == "pao-eps"
    assert len(dataset.columns) == 13
    assert len(dataset.rows) == 20
    assert data.energy_unit == "eV"
    assert data.eta_ev == pytest.approx(0.1)
    assert data.grid == "2x2x2"
    assert data.rows[0].eps1[0] == pytest.approx(1.8881384704013080e0)


def test_reads_pao_dos_and_pdos_tables():
    dos = read_dataset(DOS)
    pdos = read_dataset(PDOS)

    assert dos.kind == "dos"
    assert len(dos.rows) == 20
    assert pdos.kind == "pao-pdos"
    assert pdos.metadata["source_schema"] == 2
    assert pdos.columns[0].name == "energy_ha"
    assert pdos.columns[0].unit == "Ha"
    assert pdos.columns[2].unit == "states/eV"
    assert len(pdos.metadata["channels"]) == 8


def test_reads_current_tab_separated_pdos_manifest(tmp_path):
    manifest = tmp_path / "workflow.pao.pdos.columns.tsv"
    manifest.write_text(
        (
            "# ARES pao-pdos-manifest schema=1 columns=1\n"
            "# column\tspin\tbasis_index\tatom_index\tatom_tag\tl\tm\ttwo_j\ttwo_m_j"
            "\tchannel_label\tpaoflow_label\tpaoflow_file\n"
            "1\t0\t1\t1\t1\t0\t0\t-\t-\tSi_s\tSi_s\tSi_s.dat\n"
        ),
        encoding="utf-8",
    )

    dataset = read_dataset(manifest)

    assert dataset.kind == "pao-pdos-manifest"
    assert len(dataset.columns) == 12
    assert dataset.columns[0].name == "column"
    assert dataset.columns[1].name == "spin"
    assert dataset.rows[0][8] == "-"
    assert dataset.rows[0][11] == "Si_s.dat"


def test_pao_bands_reuses_ares_band_parser():
    dataset = read_dataset(BANDS)

    assert dataset.kind == "bands"
    assert len(dataset.rows) == 72


def test_model_tables_are_rejected(tmp_path):
    model = tmp_path / "model.pao.hr.tb"
    model.write_text(
        "# ARES pao-tb schema=1 quantity=hr\n# columns: row column re im\n1 2 3.0 4.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ArtifactError, match="model table"):
        read_dataset(model)


def test_generic_pao_columns_carry_units():
    transport = read_dataset(TRANSPORT)
    transport_units = {column.name: column.unit for column in transport.columns}
    assert transport_units["temperature_k"] == "K"
    assert transport_units["mu_ev"] == "eV"
    assert transport_units["sigma_xx"] == "S/m"
    assert transport_units["seebeck_xx"] == "V/K"

    sigma_dc = read_dataset(SIGMA_DC)
    dc_units = {column.name: column.unit for column in sigma_dc.columns}
    assert dc_units["temperature_k"] == "K"
    assert dc_units["mu_ha"] == "Ha"
    assert dc_units["kappa_xx"] == "W/(m*K)"
