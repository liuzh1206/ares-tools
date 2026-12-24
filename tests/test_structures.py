"""ares.cell 结构解析和模型测试。"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from ares_tools.ares.structures import parse_structure, read_structure
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, FileIOError, InputError

FIXTURES = Path(__file__).parent / "fixtures" / "structures"
ANGSTROM_TO_BOHR = 1.8897261246257702


def _assert_vectors(actual, expected):
    assert len(actual) == len(expected)
    for actual_row, expected_row in zip(actual, expected, strict=True):
        assert tuple(actual_row) == pytest.approx(expected_row, rel=1e-12, abs=1e-12)


def _cell(
    *,
    scale: str = "1.0",
    lattice: tuple[str, str, str] = ("1 0 0", "0 1 0", "0 0 1"),
    labels: str = "Si",
    counts: str = "1",
    mode: str = "Direct",
    atoms: tuple[str, ...] = ("0 0 0",),
) -> str:
    return "\n".join(
        [
            "title",
            scale,
            *lattice,
            labels,
            counts,
            mode,
            *atoms,
        ]
    )


def test_valid_direct_fixture():
    path = FIXTURES / "valid" / "direct_with_flags.cell"
    structure = read_structure(path)

    assert structure.title == "silicon direct"
    assert structure.source_path == path
    assert structure.species_labels == ("Si", "O")
    assert structure.species_indices == (0, 1)
    assert structure.natoms == 2
    assert structure.positions_fractional == (
        (0.25, 0.5, 0.75),
        (0.0, 0.25, 0.5),
    )
    assert structure.movement_flags == (
        (False, True, False),
        (True, False, True),
    )
    _assert_vectors(
        structure.lattice_bohr,
        (
            (4.0 * ANGSTROM_TO_BOHR, 0.0, 0.0),
            (0.0, 6.0 * ANGSTROM_TO_BOHR, 0.0),
            (0.0, 0.0, 8.0 * ANGSTROM_TO_BOHR),
        ),
    )
    _assert_vectors(structure.lattice_angstrom, ((4.0, 0.0, 0.0), (0.0, 6.0, 0.0), (0.0, 0.0, 8.0)))
    _assert_vectors(
        structure.positions_cartesian_angstrom,
        ((1.0, 3.0, 6.0), (0.0, 1.5, 4.0)),
    )
    _assert_vectors(
        structure.positions_cartesian_bohr,
        (
            (1.0 * ANGSTROM_TO_BOHR, 3.0 * ANGSTROM_TO_BOHR, 6.0 * ANGSTROM_TO_BOHR),
            (0.0, 1.5 * ANGSTROM_TO_BOHR, 4.0 * ANGSTROM_TO_BOHR),
        ),
    )


def test_valid_cartesian_fixture_and_implicit_flags():
    structure = read_structure(FIXTURES / "valid" / "cartesian_implicit_flags.cell")

    assert structure.species_labels == ("H", "He")
    assert structure.species_indices == (0, 1)
    _assert_vectors(
        structure.positions_fractional,
        ((0.0, 0.0, 0.0), (0.25, 0.5, 0.75)),
    )
    assert structure.movement_flags == (
        (True, True, True),
        (True, False, False),
    )
    _assert_vectors(structure.lattice_angstrom, ((2.0, 0.0, 0.0), (0.0, 3.0, 0.0), (0.0, 0.0, 4.0)))
    _assert_vectors(
        structure.positions_cartesian_angstrom,
        ((0.0, 0.0, 0.0), (0.5, 1.5, 3.0)),
    )


def test_selective_dynamics_fixture():
    structure = read_structure(FIXTURES / "valid" / "selective_dynamics.cell")

    assert structure.species_labels == ("Si",)
    assert structure.species_indices == (0, 0)
    assert structure.positions_fractional == (
        (0.0, 0.0, 0.0),
        (0.5, 0.5, 0.5),
    )
    assert structure.movement_flags == (
        (False, True, False),
        (True, False, True),
    )


def test_parse_structure_matches_file_read_and_has_no_source_path():
    path = FIXTURES / "valid" / "direct_with_flags.cell"
    from_file = read_structure(path)
    parsed = parse_structure(path.read_text(encoding="utf-8"))

    assert parsed.source_path is None
    assert replace(parsed, source_path=from_file.source_path) == from_file


def test_title_line_keeps_comment_text():
    text = _cell(
        mode="Direct",
        atoms=("0 0 0",),
    ).replace("title", "title # kept", 1)
    assert parse_structure(text).title == "title # kept"


def test_zero_atom_structure():
    structure = parse_structure(_cell(counts="0", atoms=()))

    assert structure.species_labels == ("Si",)
    assert structure.species_indices == ()
    assert structure.positions_fractional == ()
    assert structure.movement_flags == ()
    assert structure.natoms == 0


def test_structure_is_frozen():
    structure = read_structure(FIXTURES / "valid" / "direct_with_flags.cell")
    with pytest.raises(FrozenInstanceError):
        structure.title = "changed"


@pytest.mark.parametrize(
    ("fixture", "line", "fragment"),
    [
        ("negative_scale.cell", 2, "scale factor"),
        ("three_component_scale.cell", 2, "scale factor"),
        ("degenerate_lattice.cell", 2, "degenerate lattice"),
        ("duplicate_species.cell", 6, "duplicate species label"),
        ("count_mismatch.cell", 7, "expected 2 species counts"),
        ("bad_mode.cell", 8, "coordinate mode"),
        ("bad_flag.cell", 9, "invalid movement flag"),
        ("selective_missing_flags.cell", 10, "requires three coordinates and three movement flags"),
        ("missing_atom.cell", 10, "missing atom position"),
        ("extra_content.cell", 10, "unexpected extra content"),
    ],
)
def test_invalid_fixtures(fixture, line, fragment):
    path = FIXTURES / "invalid" / fixture
    with pytest.raises(InputError) as error:
        read_structure(path)

    assert error.value.exit_code == EXIT_INPUT
    assert f"ares.cell line {line}:" in str(error.value)
    assert fragment in str(error.value)


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        ("", "missing title"),
        ("title\n", "missing scale factor"),
        (_cell(scale="0"), "scale factor"),
        (_cell(scale="nan"), "scale factor value must be finite"),
        (
            "title\n1\n1 0 0\n0 1 0\n0 0 inf\nSi\n1\nDirect\n0 0 0\n",
            "lattice vector value must be finite",
        ),
        (
            "title\n1\n1 0\n0 1 0\n0 0 1\nSi\n1\nDirect\n0 0 0\n",
            "lattice vector must contain exactly three values",
        ),
        (_cell(labels="Si Si"), "duplicate species label"),
        (_cell(counts="-1"), "invalid species atom count"),
        (_cell(counts="x"), "invalid species atom count"),
        (_cell(atoms=("0 0 0 1",)), "atom line must contain three coordinates"),
        (_cell(atoms=("0 0 nan",)), "atom position value must be finite"),
        (
            _cell(labels="Si O", counts="1 1", atoms=("0 0 0",)),
            "missing atom position",
        ),
    ],
)
def test_inline_invalid_cells(text, fragment):
    with pytest.raises(InputError) as error:
        parse_structure(text)

    assert error.value.exit_code == EXIT_INPUT
    assert "ares.cell line" in str(error.value)
    assert fragment in str(error.value)


def test_missing_file_is_an_io_error(tmp_path):
    path = tmp_path / "missing.cell"
    with pytest.raises(FileIOError) as error:
        read_structure(path)

    assert error.value.exit_code == EXIT_IO
    assert "cannot read structure file" in str(error.value)
    assert str(path) in str(error.value)


def test_invalid_utf8_is_an_input_error(tmp_path):
    path = tmp_path / "bad.cell"
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(InputError) as error:
        read_structure(path)

    assert error.value.exit_code == EXIT_INPUT
    assert "not valid UTF-8" in str(error.value)


def test_read_structure_does_not_modify_source():
    path = FIXTURES / "valid" / "direct_with_flags.cell"
    before = path.read_bytes()
    read_structure(path)
    assert path.read_bytes() == before
