"""Dataset export rendering tests."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from ares_tools.core.errors import EXIT_INPUT, InputError
from ares_tools.core.export import render_dataset
from ares_tools.core.schemas import ColumnSpec, Dataset
from ares_tools.results.bands import read, to_dataset

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF_EIGEN = FIXTURES / "scf_si_gamma" / "ares.eigen.dat"
EIGEN_SI = FIXTURES / "bands_si_gamma" / "ares.eigen.dat"
BANDS_SI = FIXTURES / "bands_si_gamma" / "ares.bands.dat"


def test_render_json_contains_dataset_contract():
    dataset = to_dataset(read(SCF_EIGEN))

    text = render_dataset(dataset, "json")
    payload = json.loads(text)

    assert list(payload) == ["schema", "kind", "metadata", "columns", "rows"]
    assert payload["schema"] == 1
    assert payload["kind"] == "eigen"
    assert payload["metadata"]["source_format"] == "eigen"
    assert payload["columns"][0] == {"name": "spin", "unit": None}
    assert payload["columns"][8] == {"name": "eigenvalue_ev", "unit": "eV"}
    assert len(payload["rows"]) == 8
    assert payload["rows"][0][0] == 1
    assert payload["rows"][0][7] == pytest.approx(-0.1907132887393571)
    assert text.endswith("\n")


def test_render_csv_has_comment_header_and_empty_optional_cells():
    dataset = to_dataset(read(EIGEN_SI))

    text = render_dataset(dataset, "csv")
    lines = text.splitlines()

    assert lines[0] == "# schema=1"
    assert lines[1] == "# kind=eigen"
    assert lines[2].startswith("# columns=")
    assert lines[3].startswith("# metadata=")
    columns = json.loads(lines[2].removeprefix("# columns="))
    metadata = json.loads(lines[3].removeprefix("# metadata="))
    assert columns[0] == {"name": "spin", "unit": None}
    assert columns[8] == {"name": "eigenvalue_ev", "unit": "eV"}
    assert metadata["source_format"] == "eigen"
    assert metadata["spin_channels"] == [1]

    rows = list(csv.reader(io.StringIO("\n".join(lines[4:]))))
    assert rows[0][0] == "spin"
    assert rows[0][5] == "k_weight"
    assert rows[1][5] == ""
    assert rows[1][9] == ""
    assert len(rows) == 73
    assert text.endswith("\n")


def test_render_tsv_uses_tab_delimiter():
    dataset = to_dataset(read(BANDS_SI))

    text = render_dataset(dataset, "tsv")
    lines = text.splitlines()

    assert lines[0] == "# schema=1"
    assert lines[1] == "# kind=bands"
    assert "\t" in lines[4]
    assert lines[4].split("\t") == [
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
    assert len(lines[5].split("\t")) == 9


def test_render_csv_can_omit_metadata_header():
    dataset = to_dataset(read(BANDS_SI))

    text = render_dataset(dataset, "csv", include_metadata=False)
    lines = text.splitlines()

    assert lines[0].startswith("k_index,")
    assert not any(line.startswith("#") for line in lines)


def test_render_dat_is_plain_space_delimited():
    dataset = to_dataset(read(BANDS_SI))

    text = render_dataset(dataset, "dat", include_metadata=False)
    lines = text.splitlines()

    assert lines[0].startswith("k_index path_coordinate")
    assert not any(line.startswith("#") for line in lines)


def test_render_preserves_value_precision():
    dataset = to_dataset(read(SCF_EIGEN))

    rows = json.loads(render_dataset(dataset, "json"))["rows"]
    first = dataset.rows[0]
    assert rows[0][7] == first[7]
    assert rows[0][8] == first[8]


def test_render_invalid_format():
    dataset = to_dataset(read(SCF_EIGEN))

    with pytest.raises(InputError) as error:
        render_dataset(dataset, "xml")

    assert error.value.exit_code == EXIT_INPUT
    assert "unsupported export format" in str(error.value)


def test_render_row_length_mismatch():
    dataset = Dataset(
        schema=1,
        kind="test",
        metadata={},
        columns=(ColumnSpec("a"),),
        rows=((1, 2),),
    )

    with pytest.raises(InputError, match=r"row 0 has 2 values but 1 columns"):
        render_dataset(dataset, "csv")
