"""Tests for native ARES optics parsing."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.core.errors import ArtifactError
from ares_tools.results.optics import OPTICS_COMPONENTS, read, to_dataset

FIXTURE = Path(__file__).parent / "fixtures" / "optics" / "si2.optics.dat"


def test_reads_native_optics_fixture():
    data = read(FIXTURE)

    assert data.schema == 1
    assert data.energy_unit == "eV"
    assert data.tensor_order == OPTICS_COMPONENTS
    assert data.momentum_unit == "bohr^-1"
    assert data.normalization == "cartesian"
    assert data.nspin == 1
    assert data.num_bands == 16
    assert data.num_kpoints == 27
    assert data.broadening_ha == pytest.approx(4.9979078158890796e-3)
    assert len(data.rows) == 20
    assert data.rows[0].energy_ev == 0.0
    assert data.rows[0].eps1[0] == pytest.approx(data.static_epsilon[0].real)
    assert data.rows[0].eps2[0] == pytest.approx(data.static_epsilon[0].imag)


def test_optics_to_dataset_keeps_columns_and_metadata():
    dataset = to_dataset(read(FIXTURE))

    assert dataset.kind == "optics"
    assert dataset.metadata["source_schema"] == 1
    assert dataset.metadata["tensor_order"] == list(OPTICS_COMPONENTS)
    assert dataset.metadata["static_epsilon_real"]["xx"] == pytest.approx(1.9611636635713019e1)
    assert [column.name for column in dataset.columns[:3]] == [
        "energy_ev",
        "eps1_xx",
        "eps2_xx",
    ]
    assert dataset.columns[0].unit == "eV"
    assert len(dataset.rows[0]) == 13


def test_legacy_optics_without_current_metadata_is_rejected(tmp_path):
    legacy = tmp_path / "legacy.optics.dat"
    lines = FIXTURE.read_text(encoding="utf-8").splitlines()
    legacy.write_text(
        "\n".join(line for line in lines if not line.startswith("# momentum_unit=")) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ArtifactError, match="missing current optics header"):
        read(legacy)


def test_optics_zero_frequency_mismatch_is_rejected(tmp_path):
    bad = tmp_path / "bad.optics.dat"
    text = FIXTURE.read_text(encoding="utf-8")
    lines = text.splitlines()
    parts = lines[6].split()
    parts[1] = "0.0"
    lines[6] = "\t".join(parts)
    bad.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(ArtifactError, match="zero-frequency optics row"):
        read(bad)


def test_optics_bad_column_count_is_rejected(tmp_path):
    bad = tmp_path / "bad.optics.dat"
    lines = FIXTURE.read_text(encoding="utf-8").splitlines()
    lines[6] = "0.0 1.0"
    bad.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(ArtifactError, match="expected 13 columns"):
        read(bad)


def test_rejects_malformed_optics_header_prefix(tmp_path):
    bad = tmp_path / "bad.optics.dat"
    bad.write_text("# ARES opticsBAD schema=1\n", encoding="utf-8")
    with pytest.raises(ArtifactError, match="unsupported ARES optics file"):
        read(bad)
