"""ARES eigen/band parsing, filtering, and Dataset tests."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, ArtifactError, InputError
from ares_tools.core.units import HARTREE_TO_EV
from ares_tools.results.bands import (
    BandData,
    BandNode,
    EigenData,
    filter,
    read,
    to_dataset,
    to_wide_dataset,
)

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF_EIGEN = FIXTURES / "scf_si_gamma" / "ares.eigen.dat"
BANDS_SI = FIXTURES / "bands_si_gamma" / "ares.bands.dat"
EIGEN_SI = FIXTURES / "bands_si_gamma" / "ares.eigen.dat"
BANDS_O2 = FIXTURES / "bands_o2_spin" / "ares.bands.dat"
EIGEN_O2 = FIXTURES / "bands_o2_spin" / "ares.eigen.dat"

_EIGEN_HEADER = (
    "# ARES eigen schema=1 energy_units=Ha,eV k_coordinate=crystal missing=unavailable\n"
    "# calculation=bands scf_iteration=unavailable ionic_evaluation=unavailable "
    "scf_converged=unavailable\n"
    "# fermi_energy_ha=unavailable fermi_energy_ev=unavailable\n"
    "# occupation_convention=weighted_including_k_weight_and_spin_degeneracy\n"
    "# spin\tk_index\tkx\tky\tkz\tk_weight\tband_index\teigenvalue_ha\t"
    "eigenvalue_ev\tweighted_occupation\n"
)
_EIGEN_ROW = "1\t1\t0\t0\t0\tunavailable\t1\t-0.5\t-13.6\tunavailable\n"
_BANDS_HEADER = (
    "# ARES bands schema=1 energy_units=Ha,eV k_coordinate=crystal\n"
    "# node\t1\tG\n"
    "# k_index\tpath_coordinate\tkx\tky\tkz\tband_index\teigenvalue_ha\teigenvalue_ev\n"
)
_BANDS_ROW = "1\t0\t0\t0\t0\t1\t-0.5\t-13.6\n"


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_read_real_scf_eigen():
    data = read(SCF_EIGEN)

    assert isinstance(data, EigenData)
    assert data.schema == 1
    assert data.calculation == "scf"
    assert data.scf_iteration == 11
    assert data.ionic_evaluation is None
    assert data.scf_converged is True
    assert data.fermi_energy_ha == pytest.approx(0.29305229735446225)
    assert data.fermi_energy_ev == pytest.approx(7.9743592535864)
    assert data.nspin is None
    assert len(data.rows) == 8
    first = data.rows[0]
    assert first.spin == 1
    assert first.k_index == 1
    assert first.k_weight == 1.0
    assert first.band_index == 1
    assert first.eigenvalue_ha == pytest.approx(-0.1907132887393571)
    assert first.eigenvalue_ev == pytest.approx(-5.18957296212928)
    assert first.weighted_occupation == 2.0
    assert data.rows[-1].band_index == 8


def test_read_real_bands_schema_1():
    data = read(BANDS_SI)

    assert isinstance(data, BandData)
    assert data.schema == 1
    assert data.fermi_energy_ha == pytest.approx(0.29305229735446225)
    assert data.fermi_up_ha is None
    assert data.fermi_down_ha is None
    assert data.nodes == (
        BandNode(k_index=1, label="G"),
        BandNode(k_index=5, label=None),
        BandNode(k_index=9, label="L"),
    )
    assert len(data.rows) == 72
    first = data.rows[0]
    assert first.spin == 1
    assert first.k_index == 1
    assert first.path_coordinate == 0.0
    assert first.band_index == 1
    assert first.eigenvalue_ha == pytest.approx(-0.1907131878356567)
    assert first.eigenvalue_ev == pytest.approx(-5.189570216399714)


def test_read_real_bands_schema_2_spin():
    data = read(BANDS_O2)

    assert isinstance(data, BandData)
    assert data.schema == 2
    assert data.fermi_energy_ha is None
    assert data.fermi_up_ha == pytest.approx(-0.186972811513414)
    assert data.fermi_down_ha == pytest.approx(-0.39056817978878355)
    assert data.nodes[0] == BandNode(k_index=1, label="G")
    assert data.nodes[1] == BandNode(k_index=5, label=None)
    assert data.nodes[2] == BandNode(k_index=9, label="L")
    assert len(data.rows) == 216
    assert {row.spin for row in data.rows} == {1, 2}
    assert data.rows[0].spin == 1
    assert data.rows[-1].spin == 2


def test_read_whitespace_node_lines_from_current_ares(tmp_path):
    text = (
        "# ARES bands schema=1 energy_units=Ha,eV k_coordinate=crystal\n"
        "# node 1 G\n"
        "# node 2\n"
        "# k_index path_coordinate kx ky kz band_index eigenvalue_ha eigenvalue_ev\n"
        "1 0 0 0 0 1 -0.5 -13.6\n"
        "2 0.5 0.5 0 0 1 -0.4 -10.9\n"
    )
    path = _write(tmp_path, "current.bands.dat", text)

    data = read(path)

    assert data.nodes == (
        BandNode(k_index=1, label="G"),
        BandNode(k_index=2, label=None),
    )
    assert len(data.rows) == 2


def test_read_real_bands_eigen_unavailable_optional_fields():
    data = read(EIGEN_SI)

    assert isinstance(data, EigenData)
    assert data.calculation == "bands"
    assert data.scf_iteration is None
    assert data.scf_converged is None
    assert data.fermi_energy_ha == pytest.approx(0.29305229735446225)
    assert len(data.rows) == 72
    assert data.rows[0].k_weight is None
    assert data.rows[0].weighted_occupation is None


def test_read_real_spin_eigen_metadata():
    data = read(EIGEN_O2)

    assert isinstance(data, EigenData)
    assert data.fermi_up_ha == pytest.approx(-0.186972811513414)
    assert data.fermi_down_ha == pytest.approx(-0.39056817978878355)
    assert data.fermi_energy_ha == pytest.approx(-0.2887704956510988)
    assert len(data.rows) == 216
    assert {row.spin for row in data.rows} == {1, 2}
    assert all(row.k_weight is None for row in data.rows)
    assert all(row.weighted_occupation is None for row in data.rows)


def test_read_detects_format_from_first_line():
    assert isinstance(read(SCF_EIGEN), EigenData)
    assert isinstance(read(BANDS_SI), BandData)


def test_filter_spin_band_and_energy_window():
    data = read(BANDS_O2)

    up = filter(data, spin=1)
    down = filter(data, spin=2)
    combined = filter(
        data,
        spin=1,
        band_min=1,
        band_max=2,
        energy_min=-40.0,
        energy_max=-30.0,
        energy_unit="ev",
    )

    assert isinstance(up, BandData)
    assert len(up.rows) == 108
    assert {row.spin for row in up.rows} == {1}
    assert len(down.rows) == 108
    assert {row.spin for row in down.rows} == {2}
    assert len(combined.rows) == 9
    assert {(row.band_index, row.spin) for row in combined.rows} == {(1, 1)}


def test_filter_band_range_and_energy_units():
    data = read(BANDS_SI)

    banded = filter(data, band_min=2, band_max=4)
    by_ev = filter(data, energy_min=-10.0, energy_max=0.0, energy_unit="ev")
    by_ha = filter(data, energy_min=-0.5, energy_max=0.0, energy_unit="ha")

    assert len(banded.rows) == 27
    assert {row.band_index for row in banded.rows} == {2, 3, 4}
    assert len(by_ev.rows) == 12
    assert len(by_ha.rows) == 12
    assert by_ev.rows == by_ha.rows


def test_filter_no_arguments_returns_the_same_object():
    data = read(BANDS_SI)
    assert filter(data) is data


def test_filter_preserves_selected_rows_and_nodes():
    data = read(BANDS_SI)

    selected = filter(data, band_min=2, band_max=2)

    assert isinstance(selected, BandData)
    assert selected.nodes == data.nodes
    assert all(row in data.rows for row in selected.rows)
    assert len(selected.rows) == 9


def test_filter_no_rows_is_an_input_error():
    data = read(BANDS_SI)

    with pytest.raises(InputError, match="no rows match") as error:
        filter(data, spin=2)

    assert error.value.exit_code == EXIT_INPUT


@pytest.mark.parametrize(
    "kwargs",
    [
        {"spin": 0},
        {"spin": True},
        {"band_min": 0},
        {"band_min": 3, "band_max": 2},
        {"energy_min": -1.0, "energy_max": 1.0},
        {"energy_min": -1.0, "energy_max": 1.0, "energy_unit": "ry"},
        {"energy_unit": "ev"},
        {"energy_min": 1.0, "energy_max": 0.0, "energy_unit": "ev"},
        {"energy_min": float("inf"), "energy_max": 1.0, "energy_unit": "ev"},
    ],
)
def test_filter_invalid_arguments(kwargs):
    data = read(BANDS_SI)

    with pytest.raises(InputError) as error:
        filter(data, **kwargs)

    assert error.value.exit_code == EXIT_INPUT


def test_to_dataset_eigen_columns_and_metadata():
    dataset = to_dataset(read(SCF_EIGEN))

    assert dataset.schema == 1
    assert dataset.kind == "eigen"
    assert [column.name for column in dataset.columns] == [
        "spin",
        "k_index",
        "kx",
        "ky",
        "kz",
        "k_weight",
        "band_index",
        "eigenvalue_ha",
        "eigenvalue_ev",
        "weighted_occupation",
    ]
    assert [column.unit for column in dataset.columns] == [
        None,
        None,
        "crystal",
        "crystal",
        "crystal",
        None,
        None,
        "Ha",
        "eV",
        None,
    ]
    assert dataset.metadata["source_format"] == "eigen"
    assert dataset.metadata["source_schema"] == 1
    assert dataset.metadata["spin_channels"] == [1]
    assert dataset.metadata["nspin"] is None
    assert dataset.metadata["calculation"] == "scf"
    assert dataset.metadata["scf_iteration"] == 11
    assert dataset.metadata["scf_converged"] is True
    assert len(dataset.rows) == 8
    assert dataset.rows[0] == (
        1,
        1,
        0.0,
        0.0,
        0.0,
        1.0,
        1,
        -0.1907132887393571,
        -5.18957296212928,
        2.0,
    )


def test_to_dataset_bands_columns_metadata_and_spin_channels():
    dataset = to_dataset(read(BANDS_O2))

    assert dataset.schema == 1
    assert dataset.kind == "bands"
    assert [column.name for column in dataset.columns] == [
        "k_index",
        "path_coordinate",
        "kx",
        "ky",
        "kz",
        "band_index",
        "eigenvalue_ha",
        "eigenvalue_ev",
        "spin",
    ]
    assert dataset.metadata["source_format"] == "bands"
    assert dataset.metadata["source_schema"] == 2
    assert dataset.metadata["nspin"] == 2
    assert dataset.metadata["spin_channels"] == [1, 2]
    assert dataset.metadata["fermi_up_ha"] == pytest.approx(-0.186972811513414)
    assert dataset.metadata["fermi_down_ha"] == pytest.approx(-0.39056817978878355)
    assert dataset.metadata["nodes"] == [
        {"k_index": 1, "label": "G"},
        {"k_index": 5, "label": None},
        {"k_index": 9, "label": "L"},
    ]
    assert len(dataset.rows) == 216


def test_to_dataset_spin_channels_follow_filtered_rows():
    dataset = to_dataset(filter(read(BANDS_O2), spin=2))
    assert dataset.metadata["spin_channels"] == [2]


def test_to_wide_dataset_bands():
    data = read(BANDS_SI)

    dataset = to_wide_dataset(data)

    assert dataset.kind == "bands"
    assert [column.name for column in dataset.columns] == ["kline"] + [
        f"band{band}" for band in range(1, 9)
    ]
    assert [column.unit for column in dataset.columns] == ["crystal"] + ["eV"] * 8
    assert dataset.metadata["layout"] == "wide"
    assert dataset.metadata["energy_reference"] == "absolute"
    assert len(dataset.rows) == 9
    assert dataset.rows[0][0] == 0.0
    assert dataset.rows[0][1] == pytest.approx(data.rows[0].eigenvalue_ev)


def test_to_wide_dataset_bands_spin():
    data = read(BANDS_O2)

    dataset = to_wide_dataset(data)

    assert [column.name for column in dataset.columns] == ["kline"] + [
        name for band in range(1, 13) for name in (f"band{band}_up", f"band{band}_down")
    ]
    assert len(dataset.rows) == 9
    up = next(
        row for row in data.rows if row.k_index == 1 and row.band_index == 1 and row.spin == 1
    )
    down = next(
        row for row in data.rows if row.k_index == 1 and row.band_index == 1 and row.spin == 2
    )
    assert dataset.rows[0][1] == pytest.approx(up.eigenvalue_ev)
    assert dataset.rows[0][2] == pytest.approx(down.eigenvalue_ev)


def test_to_wide_dataset_bands_relative_to_fermi():
    data = read(BANDS_SI)
    fermi = data.fermi_energy_ha * HARTREE_TO_EV

    dataset = to_wide_dataset(data, relative_to_fermi=True)

    assert dataset.metadata["energy_reference"] == "fermi"
    assert dataset.metadata["fermi_energy_ev"] == pytest.approx(fermi)
    assert dataset.rows[0][1] == pytest.approx(data.rows[0].eigenvalue_ev - fermi)


def test_to_wide_dataset_bands_relative_requires_fermi():
    data = replace(
        read(BANDS_SI),
        fermi_energy_ha=None,
        fermi_up_ha=None,
        fermi_down_ha=None,
    )

    with pytest.raises(InputError, match="no Fermi energy"):
        to_wide_dataset(data, relative_to_fermi=True)


def test_to_wide_dataset_eigen_uses_k_index():
    data = read(SCF_EIGEN)

    dataset = to_wide_dataset(data)

    assert [column.name for column in dataset.columns][:3] == ["kline", "band1", "band2"]
    assert dataset.columns[0].unit is None
    assert dataset.rows[0][0] == 1
    assert dataset.metadata["kline"] == "k_index"


def test_read_missing_file_is_an_artifact_error(tmp_path):
    with pytest.raises(ArtifactError) as error:
        read(tmp_path / "missing.dat")

    assert error.value.exit_code == EXIT_ARTIFACT
    assert "not found" in str(error.value)


def test_read_invalid_utf8_is_an_artifact_error(tmp_path):
    path = tmp_path / "bad.dat"
    path.write_bytes(b"\xff\xfe")

    with pytest.raises(ArtifactError, match="not valid UTF-8"):
        read(path)


def test_read_unknown_format(tmp_path):
    path = _write(tmp_path, "unknown.dat", "# something else\n")

    with pytest.raises(ArtifactError, match="unsupported ARES bands/eigen file"):
        read(path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            _EIGEN_HEADER.replace("schema=1", "schema=2") + _EIGEN_ROW,
            "unsupported ARES eigen schema 2",
        ),
        (_EIGEN_HEADER.replace(" missing=unavailable", "") + _EIGEN_ROW, "missing-value marker"),
        (
            _EIGEN_HEADER.replace("energy_units=Ha,eV", "energy_units=Ry") + _EIGEN_ROW,
            "energy_units",
        ),
        (
            _EIGEN_HEADER.replace(
                "# spin\tk_index\tkx\tky\tkz\tk_weight\tband_index\teigenvalue_ha\t"
                "eigenvalue_ev\tweighted_occupation",
                "# spin\tk_index\tkx\tky\tkz\tk_weight\tband_index\teigenvalue_ha\teigenvalue_ev",
            )
            + _EIGEN_ROW,
            "data row before the column header",
        ),
        (
            _EIGEN_HEADER
            + _EIGEN_ROW.replace(
                "1\t1\t0\t0\t0\tunavailable\t1\t-0.5\t-13.6\t",
                "1\t1\t0\t0\t0\tunavailable\t1\t-0.5\t-13.6\n",
            ),
            "expected 10 columns",
        ),
        (_EIGEN_HEADER + _EIGEN_ROW.replace("-0.5", "unavailable"), "expected a finite number"),
        (_EIGEN_HEADER + _EIGEN_ROW.replace("-0.5", "nan"), "expected a finite number"),
        (
            _EIGEN_HEADER + _EIGEN_ROW.replace("unavailable\t1\t-0.5", "-1.0\t1\t-0.5"),
            "k_weight must be non-negative",
        ),
        (_EIGEN_HEADER, "eigen file has no data rows"),
        (
            "# ARES eigen schema=1 energy_units=Ha,eV k_coordinate=crystal missing=unavailable\n",
            "missing eigen column header",
        ),
    ],
)
def test_invalid_eigen_files(tmp_path, text, message):
    path = _write(tmp_path, "bad.eigen.dat", text)

    with pytest.raises(ArtifactError, match=message):
        read(path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            _BANDS_HEADER.replace("schema=1", "schema=3") + _BANDS_ROW,
            "unsupported ARES bands schema 3",
        ),
        (
            _BANDS_HEADER.replace("path_coordinate", "unknown") + _BANDS_ROW,
            "data row before the column header",
        ),
        (
            _BANDS_HEADER + _BANDS_ROW.replace("\n", "\n1\t0\t0\t0\t0\t1\t-0.5\n"),
            "expected 8 columns",
        ),
        (_BANDS_HEADER.replace("# node\t1\tG", "# node\t99\tG") + _BANDS_ROW, "outside 1..1"),
        (_BANDS_HEADER.replace("# node\t1\tG", "# node") + _BANDS_ROW, "malformed node line"),
        (_BANDS_HEADER, "bands file has no data rows"),
        (
            "# ARES bands schema=1 energy_units=Ha,eV k_coordinate=crystal\n",
            "missing bands column header",
        ),
    ],
)
def test_invalid_band_files(tmp_path, text, message):
    path = _write(tmp_path, "bad.bands.dat", text)

    with pytest.raises(ArtifactError, match=message):
        read(path)


def test_invalid_schema_2_spin(tmp_path):
    text = (
        "# ARES bands schema=2 energy_units=Ha,eV k_coordinate=crystal\n"
        "# k_index\tpath_coordinate\tkx\tky\tkz\tband_index\teigenvalue_ha\t"
        "eigenvalue_ev\tspin\n"
        "1\t0\t0\t0\t0\t1\t-0.5\t-13.6\t3\n"
    )
    path = _write(tmp_path, "bad.bands.dat", text)

    with pytest.raises(ArtifactError, match="spin must be 1 or 2"):
        read(path)
