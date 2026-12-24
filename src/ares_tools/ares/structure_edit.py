"""Structure editing: supercell, fixed atoms, vacuum and 2D centering."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace

from ares_tools.ares.structures import ANGSTROM_TO_BOHR, Structure
from ares_tools.core.errors import InputError

__all__ = [
    "align_z",
    "fix_atoms",
    "parse_atom_selection",
    "parse_axes",
    "supercell",
    "vacuum",
]


def supercell(structure: Structure, repeats: Sequence[int]) -> Structure:
    """Return an integer diagonal supercell, keeping species grouped."""

    if len(repeats) != 3 or any(
        isinstance(value, bool) or not isinstance(value, int) or value < 1 for value in repeats
    ):
        raise InputError(
            "supercell repeats must be three positive integers",
            hint="use --repeat NX NY NZ",
        )
    nx, ny, nz = repeats
    positions: list[tuple[float, float, float]] = []
    flags: list[tuple[bool, bool, bool]] = []
    species: list[int] = []
    for species_index in range(len(structure.species_labels)):
        atom_indices = [
            index
            for index, current in enumerate(structure.species_indices)
            if current == species_index
        ]
        for atom_index in atom_indices:
            x, y, z = structure.positions_fractional[atom_index]
            for ix in range(nx):
                for iy in range(ny):
                    for iz in range(nz):
                        positions.append(((x + ix) / nx, (y + iy) / ny, (z + iz) / nz))
                        flags.append(structure.movement_flags[atom_index])
                        species.append(species_index)

    lattice = tuple(
        tuple(component * repeat for component in row)
        for row, repeat in zip(structure.lattice_bohr, (nx, ny, nz), strict=True)
    )
    return replace(
        structure,
        lattice_bohr=lattice,
        species_indices=tuple(species),
        positions_fractional=tuple(positions),
        movement_flags=tuple(flags),
    )


def parse_atom_selection(selection: str, natoms: int) -> tuple[int, ...]:
    """Parse 1-based global atom indices such as ``1-3,5``."""

    if not isinstance(selection, str) or not selection.strip():
        raise InputError(
            "atom selection must not be empty",
            hint="use 1-based indices such as --atoms 1-3,5",
        )
    selected: set[int] = set()
    for raw in selection.split(","):
        token = raw.strip()
        if not token:
            raise InputError(
                f"invalid atom selection {selection!r}",
                hint="use comma-separated 1-based indices or ranges such as 1-3,5",
            )
        if "-" in token:
            bounds = token.split("-")
            if len(bounds) != 2:
                raise InputError(
                    f"invalid atom range {token!r}",
                    hint="use a single closed range such as 1-3",
                )
            start = _positive_int(bounds[0], token)
            stop = _positive_int(bounds[1], token)
            if start > stop:
                raise InputError(
                    f"invalid atom range {token!r}",
                    hint="the range start must not exceed its end",
                )
            selected.update(range(start, stop + 1))
        else:
            selected.add(_positive_int(token, token))
    outside = [index for index in selected if index < 1 or index > natoms]
    if outside:
        raise InputError(
            f"atom index out of range: {outside[0]}",
            hint=f"the structure contains atoms 1-{natoms}",
        )
    return tuple(sorted(selected))


def parse_axes(axes: str) -> tuple[str, ...]:
    """Parse an x/y/z direction combination such as ``xz``."""

    if not isinstance(axes, str):
        raise InputError("axes must be a string such as xyz")
    normalized = "".join(
        character for character in axes.lower() if character not in {",", " ", "\t"}
    )
    if not normalized or any(character not in {"x", "y", "z"} for character in normalized):
        raise InputError(
            f"invalid axes {axes!r}",
            hint="use a non-empty combination of x, y, and z, such as xz",
        )
    return tuple(character for character in ("x", "y", "z") if character in normalized)


def fix_atoms(
    structure: Structure,
    atoms: Sequence[int],
    axes: str,
) -> Structure:
    """Fix the selected 1-based atoms along the chosen Cartesian directions."""

    selected = tuple(sorted({int(atom) for atom in atoms}))
    outside = [index for index in selected if index < 1 or index > structure.natoms]
    if outside:
        raise InputError(
            f"atom index out of range: {outside[0]}",
            hint=f"the structure contains atoms 1-{structure.natoms}",
        )
    directions = parse_axes(axes)
    flags = [list(flags_for_atom) for flags_for_atom in structure.movement_flags]
    for atom in selected:
        for direction in directions:
            flags[atom - 1]["xyz".index(direction)] = False
    return replace(
        structure,
        movement_flags=tuple(tuple(flag) for flag in flags),
    )


def vacuum(structure: Structure, thickness: float, axis: int = 2) -> Structure:
    """Add ``thickness`` Angstrom on each side of a lattice axis and center the atoms."""

    value = float(thickness)
    if not math.isfinite(value) or value <= 0:
        raise InputError(
            "--thickness must be a positive finite number of Angstrom",
        )
    if isinstance(axis, bool) or not isinstance(axis, int) or axis not in (0, 1, 2):
        raise InputError(
            "vacuum axis must be 0 (a), 1 (b), or 2 (c)",
        )
    existing = max(0.0, _current_vacuum_angstrom(structure, axis))
    return _ase_center(structure, vacuum=existing + value, axis=axis)


def align_z(structure: Structure) -> Structure:
    """Center the atoms along the third cell axis without changing the cell."""

    return _ase_center(structure, vacuum=None)


def _current_vacuum_angstrom(structure: Structure, axis: int = 2) -> float:
    cell = structure.lattice_angstrom
    first, second = (index for index in range(3) if index != axis)
    normal = _cross(cell[first], cell[second])
    length = math.sqrt(_dot(normal, normal))
    if length == 0.0:
        raise InputError("structure lattice must have a non-zero face for the chosen axis")
    normal = tuple(component / length for component in normal)
    if _dot(normal, cell[axis]) < 0.0:
        normal = tuple(-component for component in normal)
    height = _dot(cell[axis], normal)
    projections = [_dot(position, normal) for position in structure.positions_cartesian_angstrom]
    if not projections:
        return height / 2.0
    return (height - (max(projections) - min(projections))) / 2.0


def _cross(
    first: Sequence[float],
    second: Sequence[float],
) -> tuple[float, float, float]:
    return (
        first[1] * second[2] - first[2] * second[1],
        first[2] * second[0] - first[0] * second[2],
        first[0] * second[1] - first[1] * second[0],
    )


def _dot(first: Sequence[float], second: Sequence[float]) -> float:
    return sum(left * right for left, right in zip(first, second, strict=True))


def _ase_center(
    structure: Structure,
    *,
    vacuum: float | None,
    axis: int = 2,
) -> Structure:
    try:
        from ase import Atoms
    except ImportError as error:  # pragma: no cover - ASE is a base dependency
        raise InputError(
            "ASE is required for vacuum/center operations",
            hint="install ares-tools with its base dependencies",
        ) from error

    atoms = Atoms(
        numbers=[1] * structure.natoms,
        cell=structure.lattice_angstrom,
        positions=structure.positions_cartesian_angstrom,
        pbc=True,
    )
    if vacuum is None:
        atoms.center(axis=axis)
    else:
        atoms.center(vacuum=vacuum, axis=axis)
    cell = atoms.get_cell().array
    lattice = tuple(tuple(float(component) * ANGSTROM_TO_BOHR for component in row) for row in cell)
    positions = tuple(
        tuple(float(component) for component in position)
        for position in atoms.get_scaled_positions(wrap=False)
    )
    return replace(
        structure,
        lattice_bohr=lattice,
        positions_fractional=positions,
    )


def _positive_int(raw: str, token: str) -> int:
    try:
        value = int(raw)
    except ValueError as error:
        raise InputError(
            f"invalid atom selection {token!r}",
            hint="use 1-based integer indices",
        ) from error
    if value < 1:
        raise InputError(
            f"invalid atom selection {token!r}",
            hint="atom indices are 1-based and positive",
        )
    return value
