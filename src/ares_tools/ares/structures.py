"""ares.cell 结构读取（ARES 原生结构格式）。"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from ares_tools.core.errors import FileIOError, InputError
from ares_tools.core.fs import write_text

__all__ = [
    "ANGSTROM_TO_BOHR",
    "Structure",
    "parse_structure",
    "read_structure",
    "render_structure",
    "write_structure",
]

ANGSTROM_TO_BOHR = 1.8897261246257702
_DEGENERATE_DETERMINANT = 1.0e-14


@dataclass(frozen=True)
class Structure:
    """只读结构模型；晶格和 Cartesian 坐标内部使用 Bohr。"""

    title: str
    lattice_bohr: tuple[tuple[float, float, float], ...]
    species_labels: tuple[str, ...]
    species_indices: tuple[int, ...]
    positions_fractional: tuple[tuple[float, float, float], ...]
    movement_flags: tuple[tuple[bool, bool, bool], ...]
    source_path: Path | None = None

    @property
    def natoms(self) -> int:
        return len(self.species_indices)

    @property
    def lattice_angstrom(self) -> tuple[tuple[float, float, float], ...]:
        return tuple(
            tuple(component / ANGSTROM_TO_BOHR for component in row) for row in self.lattice_bohr
        )

    @property
    def positions_cartesian_bohr(self) -> tuple[tuple[float, float, float], ...]:
        return tuple(
            _fractional_to_cartesian(position, self.lattice_bohr)
            for position in self.positions_fractional
        )

    @property
    def positions_cartesian_angstrom(self) -> tuple[tuple[float, float, float], ...]:
        return tuple(
            tuple(component / ANGSTROM_TO_BOHR for component in position)
            for position in self.positions_cartesian_bohr
        )


def read_structure(path: str | Path) -> Structure:
    """Read an ``ares.cell`` file without modifying it."""
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError(
            f"ares.cell file {source} is not valid UTF-8",
            hint="save the structure file as UTF-8",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read structure file {source}: {detail}",
            hint="check that the path exists and is readable",
        ) from error
    return replace(parse_structure(text), source_path=source)


def render_structure(structure: Structure) -> str:
    """Render a structure in the ARES ``.cell`` format."""

    expected = tuple(
        index
        for index, count in enumerate(
            _species_counts(structure.species_labels, structure.species_indices)
        )
        for _ in range(count)
    )
    if structure.species_indices != expected:
        raise InputError(
            "ares.cell writer requires atoms grouped by species label order",
            hint="reorder the structure so species labels form contiguous blocks",
        )

    title = next(
        (line for line in structure.title.splitlines() if line.strip()),
        "ARES structure",
    )
    lines = [title, "1.0"]
    for vector in structure.lattice_angstrom:
        lines.append(" ".join(f"{component:>24.16e}" for component in vector))
    lines.append(" ".join(structure.species_labels))
    counts = _species_counts(structure.species_labels, structure.species_indices)
    lines.append(" ".join(str(count) for count in counts))
    lines.append("Direct")
    selective = any(not all(flags) for flags in structure.movement_flags)
    for position, flags in zip(
        structure.positions_fractional,
        structure.movement_flags,
        strict=True,
    ):
        line = " ".join(f"{component:>24.16e}" for component in position)
        if selective:
            line += " " + " ".join("T" if free else "F" for free in flags)
        lines.append(line)
    return "\n".join(lines) + "\n"


def write_structure(
    structure: Structure,
    path: str | Path,
    *,
    force: bool = False,
) -> None:
    """Write an ``ares.cell`` file atomically without silently replacing inputs."""

    target = Path(path)
    if structure.source_path is not None and target.resolve() == structure.source_path.resolve():
        raise FileIOError(
            "refusing to overwrite the source structure file",
            hint="choose a different --output path",
        )
    write_text(target, render_structure(structure), force=force)


def _species_counts(
    labels: Sequence[str],
    species_indices: Sequence[int],
) -> tuple[int, ...]:
    counts = [0] * len(labels)
    for index in species_indices:
        counts[index] += 1
    return tuple(counts)


def parse_structure(text: str) -> Structure:
    """Parse ``ares.cell`` text into a read-only structure model."""
    if not isinstance(text, str):
        raise InputError("ares.cell input must be a string")
    if text.startswith("\ufeff"):
        text = text[1:]
    reader = _CellReader(text)
    title = reader.take_title()

    scale_line, scale_raw = reader.next_field("scale factor")
    scale = _parse_scale(scale_line, scale_raw)

    lattice_rows: list[tuple[int, tuple[float, float, float]]] = []
    for _ in range(3):
        line, raw = reader.next_field("lattice vector")
        lattice_rows.append((line, _parse_three(line, raw, "lattice vector")))
    lattice_bohr = _scale_lattice(lattice_rows, scale)
    determinant = _det3(lattice_bohr)
    if not math.isfinite(determinant) or abs(determinant) < _DEGENERATE_DETERMINANT:
        raise _cell_error(
            scale_line,
            "degenerate lattice",
            hint="the three scaled lattice vectors must span a non-zero volume",
        )

    labels_line, labels_raw = reader.next_field("species labels")
    species_labels = _parse_species(labels_line, labels_raw)

    counts_line, counts_raw = reader.next_field("species counts")
    counts = _parse_counts(counts_line, counts_raw)
    if len(counts) != len(species_labels):
        raise _cell_error(
            counts_line,
            f"expected {len(species_labels)} species counts, found {len(counts)}",
            hint="give one non-negative integer for every species label",
        )
    species_indices = tuple(index for index, count in enumerate(counts) for _ in range(count))

    mode_line, mode_raw = reader.next_field("coordinate mode")
    selective = mode_raw[0].lower() == "s"
    if selective:
        mode_line, mode_raw = reader.next_field("coordinate mode")
    cartesian = _parse_coordinate_mode(mode_line, mode_raw)

    positions_fractional: list[tuple[float, float, float]] = []
    movement_flags: list[tuple[bool, bool, bool]] = []
    for _ in range(len(species_indices)):
        line, raw = reader.next_field("atom position")
        tokens = raw.split()
        if selective:
            if len(tokens) != 6:
                raise _cell_error(
                    line,
                    "atom line requires three coordinates and three movement flags "
                    "after Selective dynamics",
                    hint="use three coordinates plus three 0/1 or F/T flags",
                )
            has_flags = True
        else:
            if len(tokens) not in (3, 6):
                raise _cell_error(
                    line,
                    "atom line must contain three coordinates and optional three movement flags",
                    hint="write 'x y z' or 'x y z 0 1 0' (or F/T flags)",
                )
            has_flags = len(tokens) == 6

        coordinates = tuple(
            _parse_finite(line, tokens[component], "atom position") for component in range(3)
        )
        if cartesian:
            cartesian_bohr = tuple(value * scale * ANGSTROM_TO_BOHR for value in coordinates)
            fractional = _cartesian_to_fractional(cartesian_bohr, lattice_bohr)
            if fractional is None:
                raise _cell_error(
                    scale_line,
                    "degenerate lattice",
                    hint="the three scaled lattice vectors must span a non-zero volume",
                )
        else:
            fractional = coordinates
        if not all(math.isfinite(component) for component in fractional):
            raise _cell_error(line, "atom position must be finite")
        positions_fractional.append(fractional)

        if has_flags:
            movement_flags.append(
                (
                    _parse_flag(line, tokens[3]),
                    _parse_flag(line, tokens[4]),
                    _parse_flag(line, tokens[5]),
                )
            )
        else:
            movement_flags.append((True, True, True))

    reader.ensure_end()
    return Structure(
        title=title,
        lattice_bohr=lattice_bohr,
        species_labels=species_labels,
        species_indices=species_indices,
        positions_fractional=tuple(positions_fractional),
        movement_flags=tuple(movement_flags),
    )


class _CellReader:
    def __init__(self, text: str) -> None:
        self._lines = text.splitlines()
        self._index = 0

    def take_title(self) -> str:
        if not self._lines:
            raise _cell_error(1, "missing title", hint="the first line is the title")
        title = self._lines[0]
        self._index = 1
        return title

    def next_field(self, field: str) -> tuple[int, str]:
        while self._index < len(self._lines):
            line = self._index + 1
            raw = self._lines[self._index]
            self._index += 1
            content = _strip_comment(raw)
            if content:
                return line, content
        raise _cell_error(
            len(self._lines) + 1,
            f"missing {field}",
            hint="the file ends before the required fields",
        )

    def ensure_end(self) -> None:
        while self._index < len(self._lines):
            line = self._index + 1
            raw = self._lines[self._index]
            self._index += 1
            if _strip_comment(raw):
                raise _cell_error(
                    line,
                    "unexpected extra content after atom coordinates",
                    hint="remove extra fields or blank/comment the trailing text",
                )


def _cell_error(line: int, reason: str, *, hint: str | None = None) -> InputError:
    return InputError(f"ares.cell line {line}: {reason}", hint=hint)


def _strip_comment(raw: str) -> str:
    return raw.split("#", 1)[0].strip()


def _parse_scale(line: int, raw: str) -> float:
    tokens = raw.split()
    if len(tokens) != 1:
        raise _cell_error(
            line,
            "scale factor must be a single positive finite number",
            hint="ares.cell does not use POSCAR negative-volume or three-component scaling",
        )
    scale = _parse_finite(line, tokens[0], "scale factor")
    if scale <= 0.0:
        raise _cell_error(
            line,
            "scale factor must be a single positive finite number",
            hint="ares.cell does not use POSCAR negative-volume or three-component scaling",
        )
    return scale


def _parse_three(line: int, raw: str, field: str) -> tuple[float, float, float]:
    tokens = raw.split()
    if len(tokens) != 3:
        raise _cell_error(line, f"{field} must contain exactly three values")
    return (
        _parse_finite(line, tokens[0], field),
        _parse_finite(line, tokens[1], field),
        _parse_finite(line, tokens[2], field),
    )


def _parse_finite(line: int, token: str, field: str) -> float:
    try:
        value = float(token)
    except ValueError as error:
        raise _cell_error(line, f"invalid {field} value {token!r}") from error
    if not math.isfinite(value):
        raise _cell_error(line, f"{field} value must be finite")
    return value


def _parse_species(line: int, raw: str) -> tuple[str, ...]:
    labels = tuple(raw.split())
    if not labels:
        raise _cell_error(line, "species labels must not be empty")
    seen: set[str] = set()
    for label in labels:
        if label in seen:
            raise _cell_error(line, f"duplicate species label {label!r}")
        seen.add(label)
    return labels


def _parse_counts(line: int, raw: str) -> tuple[int, ...]:
    tokens = raw.split()
    if not tokens:
        raise _cell_error(line, "species counts must not be empty")
    counts: list[int] = []
    for token in tokens:
        if not token.isascii() or not token.isdigit():
            raise _cell_error(line, f"invalid species atom count {token!r}")
        counts.append(int(token))
    return tuple(counts)


def _parse_coordinate_mode(line: int, raw: str) -> bool:
    first = raw[0].lower()
    if first == "d":
        return False
    if first in {"c", "k"}:
        return True
    raise _cell_error(
        line,
        "coordinate mode must be Direct or Cartesian",
        hint="use Direct for fractional coordinates or Cartesian for Cartesian coordinates",
    )


def _parse_flag(line: int, token: str) -> bool:
    if token == "0" or token.upper() == "F":
        return False
    if token == "1" or token.upper() == "T":
        return True
    raise _cell_error(
        line,
        f"invalid movement flag {token!r}; expected 0, 1, F or T",
    )


def _scale_lattice(
    rows: list[tuple[int, tuple[float, float, float]]], scale: float
) -> tuple[tuple[float, float, float], ...]:
    lattice: list[tuple[float, float, float]] = []
    for line, row in rows:
        scaled = tuple(component * scale * ANGSTROM_TO_BOHR for component in row)
        if not all(math.isfinite(component) for component in scaled):
            raise _cell_error(line, "lattice vector value must be finite")
        lattice.append(scaled)
    return tuple(lattice)


def _det3(lattice: tuple[tuple[float, float, float], ...]) -> float:
    a, b, c = lattice
    return (
        a[0] * (b[1] * c[2] - b[2] * c[1])
        - a[1] * (b[0] * c[2] - b[2] * c[0])
        + a[2] * (b[0] * c[1] - b[1] * c[0])
    )


def _dot(lhs: tuple[float, float, float], rhs: tuple[float, float, float]) -> float:
    return lhs[0] * rhs[0] + lhs[1] * rhs[1] + lhs[2] * rhs[2]


def _cross(
    lhs: tuple[float, float, float], rhs: tuple[float, float, float]
) -> tuple[float, float, float]:
    return (
        lhs[1] * rhs[2] - lhs[2] * rhs[1],
        lhs[2] * rhs[0] - lhs[0] * rhs[2],
        lhs[0] * rhs[1] - lhs[1] * rhs[0],
    )


def _cartesian_to_fractional(
    cartesian_bohr: tuple[float, float, float],
    lattice_bohr: tuple[tuple[float, float, float], ...],
) -> tuple[float, float, float] | None:
    determinant = _det3(lattice_bohr)
    if not math.isfinite(determinant) or abs(determinant) < _DEGENERATE_DETERMINANT:
        return None
    a, b, c = lattice_bohr
    return (
        _dot(cartesian_bohr, _cross(b, c)) / determinant,
        _dot(cartesian_bohr, _cross(c, a)) / determinant,
        _dot(cartesian_bohr, _cross(a, b)) / determinant,
    )


def _fractional_to_cartesian(
    fractional: tuple[float, float, float],
    lattice_bohr: tuple[tuple[float, float, float], ...],
) -> tuple[float, float, float]:
    return tuple(
        sum(fractional[axis] * lattice_bohr[axis][component] for axis in range(3))
        for component in range(3)
    )
