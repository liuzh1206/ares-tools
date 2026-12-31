"""Tests for ARES-EPC text/YAML result parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.core.errors import ArtifactError
from ares_tools.results.epc import (
    EPC_KIND_ARTIFACTS,
    EPC_PLOT_KINDS,
    detect_kind,
    read_alpha2f,
    read_dataset,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
)

EPC_FIXTURES = Path(__file__).parent / "fixtures" / "epc"
ALPHA2F = EPC_FIXTURES / "elph_alpha2f.dat"
TOTAL_LAMBDA = EPC_FIXTURES / "elph_total_lambda.yaml"
PHONON_SPECTRUM = EPC_FIXTURES / "phonon_spectrum.dat"
PHONON_DOS = EPC_FIXTURES / "phonon_dos.dat"
PHONON_THERMAL = EPC_FIXTURES / "phonon_thermal.yaml"
SC_MAD = EPC_FIXTURES / "sc_mad_tc.yaml"
SC_MCMILLAN = EPC_FIXTURES / "sc_mcmillan_tc.yaml"
SC_ELIASHBERG = EPC_FIXTURES / "sc_eliashberg_tc.yaml"
PHONON_SPECTRUM_CONNECTED = EPC_FIXTURES / "phonon_spectrum_connected.dat"
PHONON_DOS_PROJECTED = EPC_FIXTURES / "phonon_dos_projected.dat"


def test_detects_epc_result_kinds():
    assert detect_kind(ALPHA2F) == "alpha2f"
    assert detect_kind(TOTAL_LAMBDA) == "total-lambda"
    assert detect_kind(PHONON_SPECTRUM) == "phonon-spectrum"
    assert detect_kind(PHONON_DOS) == "phonon-dos"
    assert detect_kind(PHONON_THERMAL) == "phonon-thermal"
    assert detect_kind(PHONON_SPECTRUM_CONNECTED) == "phonon-spectrum-connected"
    assert detect_kind(PHONON_DOS_PROJECTED) == "phonon-dos-projected"
    assert detect_kind(SC_MAD) == "sc-mad"
    assert detect_kind(SC_MCMILLAN) == "sc-mcmillan"


def test_plot_kinds_cover_all_registered_epc_results():
    assert set(EPC_PLOT_KINDS) == set(EPC_KIND_ARTIFACTS)


def test_reads_alpha2f_table():
    table = read_dataset(ALPHA2F)

    assert table.kind == "elph_alpha2f"
    assert table.metadata["schema_version"] == 1
    assert [column.name for column in table.columns] == [
        "broadening_ev",
        "omega_thz",
        "alpha2f",
        "lambda_cum",
    ]
    assert table.columns[0].unit == "eV"
    assert len(table.rows) == 3010

    blocks = read_alpha2f(ALPHA2F)
    assert blocks.method == "double-delta"
    assert len(blocks.blocks) == 10
    assert blocks.blocks[0].broadening_ev == 0.05
    assert len(blocks.blocks[0].omega_thz) == 301


def test_reads_total_lambda_yaml_by_joining_sequences():
    dataset = read_dataset(TOTAL_LAMBDA)

    assert dataset.kind == "elph_total_lambda"
    assert [column.name for column in dataset.columns] == [
        "broadening_ev",
        "fermi_energy_ev",
        "dos_ef_per_spin",
        "lambda",
    ]
    assert len(dataset.rows) == 10
    assert dataset.columns[1].unit == "eV"
    assert dataset.rows[0][3] > 0.0


def test_reads_phonon_dispersion_and_dos():
    spectrum = read_phonon_spectrum(PHONON_SPECTRUM)
    dos = read_phonon_dos(PHONON_DOS)
    projected = read_phonon_dos(PHONON_DOS_PROJECTED)

    assert spectrum.labels == ("G", "X", "L")
    assert spectrum.counts == (1, 2, 1)
    assert len(spectrum.distance) == 5
    assert len(spectrum.frequencies[0]) == 3
    assert dos.frequency_thz == (0.0, 1.0, 2.0, 3.0)
    assert dos.total == (0.0, 0.2, 0.5, 0.3)
    assert [name for name, _values in dos.cartesian] == ["dos_x", "dos_y", "dos_z"]
    assert dos.projected == ()
    assert [name for name, _values in projected.projected] == ["elem_Si", "atom_Si0"]
    assert len(read_dataset(PHONON_DOS).rows) == 4


def test_reads_phonon_thermal_yaml():
    data = read_phonon_thermal(PHONON_THERMAL)

    assert data.temperatures == (0.0, 300.0)
    assert data.zero_point_energy_ev == 0.1
    assert data.free_energy[0] == 0.1


def test_reads_generic_entries_and_scalar_yaml():
    mad = read_dataset(SC_MAD)
    mcmillan = read_dataset(SC_MCMILLAN)
    eliashberg = read_dataset(SC_ELIASHBERG)

    assert mad.kind == "sc_tc"
    assert mad.metadata["method"] == "MAD"
    assert mcmillan.kind == "sc_tc"
    assert mcmillan.metadata["method"] == "McMillan"
    assert len(mad.rows) == 10
    assert [column.name for column in mad.columns] == [
        "broadening_ev",
        "lambda",
        "omega_log_thz",
        "omega_log_k",
        "omega_2_thz",
        "omega_2_k",
        "tc_k",
    ]
    assert eliashberg.kind == "sc_eliashberg_tc"
    assert len(eliashberg.rows) == 1
    assert "tc_k" in [column.name for column in eliashberg.columns]


def test_epc_yaml_rejects_non_finite_values(tmp_path):
    bad = tmp_path / "phonon_thermal.yaml"
    bad.write_text(
        PHONON_THERMAL.read_text(encoding="utf-8").replace(
            "free_energy_ev: 0.08", "free_energy_ev: .nan"
        ),
        encoding="utf-8",
    )
    with pytest.raises(ArtifactError, match="non-finite"):
        read_phonon_thermal(bad)


def test_epc_total_lambda_missing_field_raises_artifact_error(tmp_path):
    bad = tmp_path / "elph_total_lambda.yaml"
    bad.write_text(
        "format: ares-epc\n"
        "artifact: elph_total_lambda\n"
        "schema_version: 1\n"
        "fermi_dos:\n"
        "  - temperature_k: 300.0\n"
        "    broadening_ev: 0.1\n"
        "    dos_ef_per_spin: 0.2\n"
        "entries:\n"
        "  - temperature_k: 300.0\n"
        "    broadening_ev: 0.1\n"
        "    lambda: 1.0\n"
        "  - temperature_k: 300.0\n"
        "    lambda: 1.2\n",
        encoding="utf-8",
    )
    with pytest.raises(ArtifactError, match="entries\\[1\\] missing broadening_ev"):
        read_dataset(bad)


def test_sc_tc_requires_current_artifact_and_known_method(tmp_path):
    legacy = tmp_path / "legacy.yaml"
    legacy.write_text(
        SC_MAD.read_text(encoding="utf-8").replace("artifact: sc_tc", "artifact: sc_mad_tc"),
        encoding="utf-8",
    )
    with pytest.raises(ArtifactError, match="unsupported EPC artifact"):
        read_dataset(legacy)

    unknown_method = tmp_path / "unknown-method.yaml"
    unknown_method.write_text(
        SC_MAD.read_text(encoding="utf-8").replace("method: MAD", "method: Unknown"),
        encoding="utf-8",
    )
    with pytest.raises(ArtifactError, match="unsupported sc_tc method"):
        detect_kind(unknown_method)
