"""Tests for ares-pao text result parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.core.errors import ArtifactError
from ares_tools.results.pao import (
    detect_kind,
    read_dataset,
    read_pao_eps,
)

PAO_FIXTURES = Path(__file__).parent / "fixtures" / "pao"
EPS = PAO_FIXTURES / "workflow.pao.eps.dat"
DOS = PAO_FIXTURES / "workflow.pao.dos.dat"
PDOS = PAO_FIXTURES / "workflow.pao.pdos.dat"
TRANSPORT = PAO_FIXTURES / "workflow.pao.transport.dat"
BANDS = Path(__file__).parent / "fixtures" / "ares_runs" / "bands_si_gamma" / "ares.bands.dat"


def test_detects_pao_result_kinds():
    assert detect_kind(EPS) == "eps"
    assert detect_kind(DOS) == "dos"
    assert detect_kind(PDOS) == "pdos"
    assert detect_kind(TRANSPORT) == "pao-transport"
    assert detect_kind(BANDS) == "bands"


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
