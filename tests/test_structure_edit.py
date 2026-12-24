"""Tests for ares.cell writing and structure editing operations."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from ares_tools.ares.structure_edit import (
    align_z,
    fix_atoms,
    parse_atom_selection,
    parse_axes,
    supercell,
    vacuum,
)
from ares_tools.ares.structures import (
    parse_structure,
    read_structure,
    render_structure,
    write_structure,
)
from ares_tools.core.errors import FileIOError, InputError

FIXTURES = Path(__file__).parent / "fixtures" / "structures"
DIRECT = FIXTURES / "valid" / "direct_with_flags.cell"


def _assert_nested(actual, expected):
    assert len(actual) == len(expected)
    for actual_row, expected_row in zip(actual, expected, strict=True):
        assert actual_row == pytest.approx(expected_row)


def test_render_structure_round_trip():
    structure = read_structure(DIRECT)

    rendered = render_structure(structure)
    reparsed = parse_structure(rendered)

    assert reparsed.title == structure.title
    assert reparsed.species_labels == structure.species_labels
    assert reparsed.species_indices == structure.species_indices
    _assert_nested(reparsed.lattice_bohr, structure.lattice_bohr)
    _assert_nested(reparsed.positions_fractional, structure.positions_fractional)
    assert reparsed.movement_flags == structure.movement_flags


def test_render_structure_omits_flags_when_all_atoms_are_free():
    structure = replace(
        read_structure(DIRECT),
        movement_flags=((True, True, True), (True, True, True)),
    )

    rendered = render_structure(structure)
    lines = rendered.splitlines()
    direct = lines.index("Direct")
    assert all(len(line.split()) == 3 for line in lines[direct + 1 :])


def test_render_structure_requires_species_grouping():
    structure = replace(read_structure(DIRECT), species_indices=(1, 0))

    with pytest.raises(InputError, match="grouped by species"):
        render_structure(structure)


def test_write_structure_refuses_source_and_requires_force(tmp_path):
    target = tmp_path / "structure.cell"
    write_structure(read_structure(DIRECT), target, force=True)
    structure = read_structure(target)

    with pytest.raises(FileIOError, match="source structure"):
        write_structure(structure, target, force=True)

    free = replace(structure, source_path=None)
    write_structure(free, target, force=True)
    with pytest.raises(FileIOError, match="already exists"):
        write_structure(free, target)
    write_structure(free, target, force=True)


def test_supercell_keeps_species_grouped_and_flags():
    structure = read_structure(DIRECT)

    result = supercell(structure, (2, 1, 1))

    assert result.natoms == 4
    assert result.species_indices == (0, 0, 1, 1)
    assert result.lattice_bohr[0][0] == pytest.approx(structure.lattice_bohr[0][0] * 2)
    assert result.movement_flags == (
        structure.movement_flags[0],
        structure.movement_flags[0],
        structure.movement_flags[1],
        structure.movement_flags[1],
    )


def test_fix_atoms_supports_axis_combinations():
    structure = read_structure(DIRECT)

    result = fix_atoms(structure, (1,), "xz")

    assert result.movement_flags[0] == (False, True, False)
    assert result.movement_flags[1] == structure.movement_flags[1]
    assert parse_axes("x, z") == ("x", "z")


def test_parse_atom_selection_ranges_and_errors():
    assert parse_atom_selection("1-2,4", 4) == (1, 2, 4)
    with pytest.raises(InputError, match="out of range"):
        parse_atom_selection("5", 4)
    with pytest.raises(InputError, match="start must not exceed"):
        parse_atom_selection("3-1", 4)
    with pytest.raises(InputError, match="invalid axes"):
        parse_axes("q")


def test_vacuum_adds_thickness_on_each_side_and_centers():
    structure = read_structure(DIRECT)

    result = vacuum(structure, 5.0)

    assert result.lattice_angstrom[2][2] == pytest.approx(18.0)
    zs = [position[2] for position in result.positions_fractional]
    assert min(zs) + max(zs) == pytest.approx(1.0)


def test_vacuum_can_target_another_cell_axis():
    structure = read_structure(DIRECT)

    result = vacuum(structure, 5.0, axis=0)

    assert result.lattice_angstrom[0][0] == pytest.approx(14.0)
    xs = [position[0] for position in result.positions_fractional]
    assert min(xs) + max(xs) == pytest.approx(1.0)
    with pytest.raises(InputError, match="axis"):
        vacuum(structure, 5.0, axis=3)


def test_align_z_centers_without_changing_cell():
    structure = read_structure(DIRECT)

    result = align_z(structure)

    assert result.lattice_bohr == structure.lattice_bohr
    zs = [position[2] for position in result.positions_fractional]
    assert min(zs) + max(zs) == pytest.approx(1.0)
