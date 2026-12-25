"""k 点片段生成和 line 路径。

只生成 ``[kpoints]`` TOML 片段，不直接写完整 ``ares.toml``。
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ares_tools.ares import vocabulary
from ares_tools.ares.structures import Structure
from ares_tools.core import toml_render
from ares_tools.core.errors import FileIOError, InputError

__all__ = [
    "KPOINT_MODES",
    "ase_auto_path",
    "build_fragment",
    "parse_explicit_points",
    "parse_generators",
    "parse_manual_path",
    "read_explicit_points",
    "read_manual_path",
    "render_fragment",
]

KPOINT_MODES = ("gamma", "automatic", "spacing", "reduced", "explicit", "line")


def _read_text(path: str | Path, what: str) -> str:
    source = Path(path)
    try:
        return source.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError(
            f"{what} {source} is not valid UTF-8",
            hint="save the input file as UTF-8",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read {what} {source}: {detail}",
            hint="check that the path exists and is readable",
        ) from error


def _numbers(text: str, count: int, what: str) -> list[float]:
    tokens = [token for token in re.split(r"[\s,]+", text.strip()) if token]
    if len(tokens) != count:
        raise InputError(
            f"{what} must contain exactly {count} numbers, got {len(tokens)}",
            hint="use comma- or whitespace-separated numbers",
        )
    values: list[float] = []
    for token in tokens:
        try:
            value = float(token)
        except ValueError as error:
            raise InputError(f"{what} contains a non-numeric value {token!r}") from error
        if not math.isfinite(value):
            raise InputError(f"{what} must contain finite numbers")
        values.append(value)
    return values


def _path_node(raw: str, position: int) -> list[Any]:
    stripped = raw.strip()
    if not stripped:
        raise InputError(f"k-point path node {position} is empty")
    label: str | None = None
    values = stripped
    if ":" in stripped:
        label_text, values = stripped.split(":", 1)
        label = label_text.strip()
        if not label:
            raise InputError(f"k-point path node {position} has an empty label")
    coordinates = _numbers(values, 3, f"k-point path node {position}")
    if label is None:
        return coordinates
    return [label, *coordinates]


def parse_manual_path(text: str) -> list[list[Any]]:
    """Parse ``label:x,y,z;x,y,z`` style k-point path text."""

    if "|" in text:
        raise InputError(
            "discontinuous k-point path",
            hint="provide one continuous path per task; split disconnected segments",
        )
    parts = text.split(";")
    if not text.strip() or any(not part.strip() for part in parts):
        raise InputError("k-point path must contain at least two nodes")
    nodes = [_path_node(part, index) for index, part in enumerate(parts, 1)]
    return _validate_path_nodes(nodes)


def read_manual_path(path: str | Path) -> list[list[Any]]:
    """Read one k-point path node per non-comment line."""

    lines = _read_text(path, "k-point path file")
    nodes: list[str] = []
    for line in lines.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        nodes.append(stripped)
    if not nodes:
        raise InputError("k-point path file contains no nodes")
    return parse_manual_path(";".join(nodes))


def _validate_path_nodes(path: Sequence[Sequence[Any]]) -> list[list[Any]]:
    if isinstance(path, (str, bytes)) or not isinstance(path, Sequence):
        raise InputError("k-point path must be a sequence of nodes")
    if len(path) < 2:
        raise InputError(
            "k-point path must contain at least two nodes",
            hint="provide at least two distinct node coordinates",
        )
    normalized: list[list[Any]] = []
    for index, node in enumerate(path):
        if not isinstance(node, (list, tuple)) or len(node) not in (3, 4):
            raise InputError(
                f"k-point path node {index + 1} must contain three coordinates "
                "or a label and three coordinates"
            )
        if len(node) == 4:
            label = node[0]
            coordinates = node[1:]
            if not isinstance(label, str) or not label.strip():
                raise InputError(f"k-point path node {index + 1} label must be a non-empty string")
            normalized.append(
                [label.strip(), *_finite_vector(coordinates, 3, "k-point path coordinates")]
            )
        else:
            normalized.append(_finite_vector(node, 3, "k-point path coordinates"))
    for index in range(1, len(normalized)):
        previous = normalized[index - 1][-3:]
        current = normalized[index][-3:]
        if all(
            math.isclose(left, right, rel_tol=0.0, abs_tol=1e-12)
            for left, right in zip(previous, current, strict=True)
        ):
            raise InputError(
                f"k-point path nodes {index} and {index + 1} coincide",
                hint="remove duplicate adjacent nodes",
            )
    return normalized


def _finite_vector(value: Sequence[Any], count: int, what: str) -> list[float]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence) or len(value) != count:
        raise InputError(f"{what} must contain exactly {count} numbers")
    numbers: list[float] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise InputError(f"{what} must contain finite numbers")
        number = float(item)
        if not math.isfinite(number):
            raise InputError(f"{what} must contain finite numbers")
        numbers.append(number)
    return numbers


def _parse_point_line(line: str, line_number: int) -> list[float]:
    tokens = [token for token in re.split(r"[\s,]+", line.strip()) if token]
    if len(tokens) != 4:
        raise InputError(
            f"explicit k-point line {line_number} must contain four numbers",
            hint="use kx ky kz weight",
        )
    values: list[float] = []
    for token in tokens:
        try:
            value = float(token)
        except ValueError as error:
            raise InputError(
                f"explicit k-point line {line_number} contains a non-numeric value {token!r}"
            ) from error
        if not math.isfinite(value):
            raise InputError(f"explicit k-point line {line_number} must contain finite numbers")
        values.append(value)
    return values


def parse_explicit_points(text: str) -> list[list[float]]:
    """Parse one explicit k point per line."""

    points: list[list[float]] = []
    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        points.append(_parse_point_line(line, line_number))
    return _validate_points(points)


def read_explicit_points(path: str | Path) -> list[list[float]]:
    """Read explicit k points from a text file."""

    return parse_explicit_points(_read_text(path, "explicit k-point file"))


def _validate_points(points: Sequence[Sequence[Any]]) -> list[list[float]]:
    if isinstance(points, (str, bytes)) or not isinstance(points, Sequence):
        raise InputError("explicit k-point list must be a sequence")
    if not points:
        raise InputError("explicit k-point list must not be empty")
    normalized: list[list[float]] = []
    weights: list[float] = []
    for index, point in enumerate(points, 1):
        if not isinstance(point, (list, tuple)) or len(point) != 4:
            raise InputError(f"explicit k point {index} must contain four numbers")
        coordinates = _finite_vector(point[:3], 3, f"explicit k point {index} coordinates")
        weight = _finite_vector([point[3]], 1, f"explicit k point {index} weight")[0]
        if weight <= 0.0:
            raise InputError(f"explicit k point {index} weight must be positive")
        normalized.append([*coordinates, weight])
        weights.append(weight)
    if not math.isclose(sum(weights), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise InputError(
            "explicit k-point weights must sum to 1",
            hint="normalize the weights manually; the tool does not rescale them",
        )
    return normalized


def parse_generators(text: str) -> list[list[float]]:
    """Parse a 3x3 reduced-kpoint generating matrix."""

    rows_text = text.split(";")
    if len(rows_text) != 3 or any(not row.strip() for row in rows_text):
        raise InputError(
            "reduced k-point generators must contain three rows",
            hint="use row0;row1;row2 with three numbers per row",
        )
    rows = [
        _numbers(row, 3, f"reduced k-point generator row {index}")
        for index, row in enumerate(rows_text, 1)
    ]
    return _validate_generators(rows)


def _validate_generators(generators: Sequence[Sequence[Any]]) -> list[list[float]]:
    if (
        isinstance(generators, (str, bytes))
        or not isinstance(generators, Sequence)
        or len(generators) != 3
    ):
        raise InputError("reduced k-point generators must be a 3x3 matrix")
    rows: list[list[float]] = []
    for index, row in enumerate(generators, 1):
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise InputError(f"reduced k-point generator row {index} must contain three numbers")
        rows.append(_finite_vector(row, 3, f"reduced k-point generator row {index}"))
    determinant = (
        rows[0][0] * (rows[1][1] * rows[2][2] - rows[1][2] * rows[2][1])
        - rows[0][1] * (rows[1][0] * rows[2][2] - rows[1][2] * rows[2][0])
        + rows[0][2] * (rows[1][0] * rows[2][1] - rows[1][1] * rows[2][0])
    )
    if abs(determinant) < 1e-12:
        raise InputError(
            "reduced k-point generators must form a non-singular basis",
            hint="provide three linearly independent generating vectors",
        )
    return rows


def _reject_options(mode: str, **options: Any) -> None:
    forbidden = [name for name, value in options.items() if value is not None]
    if forbidden:
        joined = ", ".join(forbidden)
        raise InputError(f"{joined} is not valid for kpoints mode {mode!r}")


def _validate_pbc(pbc: Sequence[Any]) -> tuple[bool, bool, bool]:
    if isinstance(pbc, (str, bytes)) or not isinstance(pbc, Sequence) or len(pbc) != 3:
        raise InputError(
            "--pbc must contain exactly three 0/1 values",
            hint="for example, use 1 1 0 for a 2D structure",
        )
    flags: list[bool] = []
    for value in pbc:
        if isinstance(value, bool):
            flags.append(value)
        elif isinstance(value, int) and not isinstance(value, bool) and value in (0, 1):
            flags.append(bool(value))
        else:
            raise InputError(
                "--pbc must contain exactly three 0/1 values",
                hint="for example, use 1 1 0 for a 2D structure",
            )
    if not any(flags):
        raise InputError(
            "--pbc must have at least one periodic direction",
            hint="use at least one of 1 1 1, 1 1 0, or 1 0 0",
        )
    return flags[0], flags[1], flags[2]


def _ase_path_nodes(
    segment: str,
    special_points: Mapping[str, Any],
) -> list[list[Any]]:
    labels = sorted(special_points, key=len, reverse=True)
    nodes: list[list[Any]] = []
    position = 0
    while position < len(segment):
        for label in labels:
            if segment.startswith(label, position):
                coordinates = [float(value) for value in special_points[label]]
                nodes.append([label, *coordinates])
                position += len(label)
                break
        else:
            raise InputError(
                f"cannot parse ASE k-point path segment {segment!r} at position {position}",
                hint="supply a manual --path for this structure",
            )
    if not nodes:
        raise InputError("ASE returned an empty k-point path segment")
    return nodes


def ase_auto_path(
    structure: Structure,
    *,
    pbc: Sequence[Any] = (1, 1, 1),
) -> tuple[list[list[Any]], tuple[str, ...]]:
    """Generate a line-path node list and informational notes from ASE's default path."""

    flags = _validate_pbc(pbc)
    from ase.cell import Cell

    cell = Cell([list(row) for row in structure.lattice_angstrom])
    band_path = cell.bandpath(pbc=flags)
    segments = [segment.strip() for segment in band_path.path.split(",") if segment.strip()]
    if not segments:
        raise InputError("ASE did not return a k-point path")
    first_segment = segments[0]
    nodes = _ase_path_nodes(first_segment, band_path.special_points)
    notes: list[str] = []
    if len(segments) > 1:
        notes.append(
            "ASE default path has "
            f"{len(segments)} disconnected segments; using the first segment "
            f"{first_segment!r}; provide --path for the other segments"
        )
    if flags != (True, True, True):
        values = ", ".join("1" if flag else "0" for flag in flags)
        notes.append(f"ASE band path uses pbc = [{values}]")
    return nodes, tuple(notes)


def _binary_shift(shift: Sequence[Any]) -> list[int]:
    values = _finite_vector(shift, 3, "k-point shift")
    if any(value not in (0.0, 1.0) for value in values):
        raise InputError("k-point shift components must be 0 or 1 for automatic/spacing mode")
    return [int(value) for value in values]


def build_fragment(
    mode: str,
    *,
    grid: Sequence[int] | None = None,
    shift: Sequence[float] | None = None,
    spacing: float | None = None,
    generators: Sequence[Sequence[float]] | None = None,
    points: Sequence[Sequence[float]] | None = None,
    npoints: int | None = None,
    path: Sequence[Sequence[Any]] | None = None,
) -> dict[str, Any]:
    """Validate explicit-mode inputs and return a canonical ``kpoints`` mapping."""

    if mode not in KPOINT_MODES:
        raise InputError(
            f"unknown kpoints mode {mode!r}",
            hint=f"choose one of: {', '.join(KPOINT_MODES)}",
        )
    if mode == "gamma":
        _reject_options(
            mode,
            grid=grid,
            shift=shift,
            spacing=spacing,
            generators=generators,
            points=points,
            npoints=npoints,
            path=path,
        )
        return {"mode": "gamma"}
    if mode == "automatic":
        _reject_options(
            mode,
            spacing=spacing,
            generators=generators,
            points=points,
            npoints=npoints,
            path=path,
        )
        if grid is None:
            raise InputError("automatic mode requires --grid")
        result: dict[str, Any] = {
            "mode": "automatic",
            "grid": _positive_int_vector(grid, "k-point grid"),
        }
        if shift is not None:
            result["shift"] = _binary_shift(shift)
        return result
    if mode == "spacing":
        _reject_options(
            mode,
            grid=grid,
            generators=generators,
            points=points,
            npoints=npoints,
            path=path,
        )
        if spacing is None:
            raise InputError("spacing mode requires --spacing")
        if isinstance(spacing, bool) or not isinstance(spacing, (int, float)):
            raise InputError("k-point spacing must be a finite positive number")
        spacing_value = float(spacing)
        if not math.isfinite(spacing_value) or spacing_value <= 0.0:
            raise InputError("k-point spacing must be a finite positive number")
        result = {"mode": "spacing", "spacing": spacing_value}
        if shift is not None:
            result["shift"] = _binary_shift(shift)
        return result
    if mode == "reduced":
        _reject_options(
            mode,
            grid=grid,
            spacing=spacing,
            points=points,
            npoints=npoints,
            path=path,
        )
        if generators is None:
            raise InputError("reduced mode requires --generators")
        result = {"mode": "reduced", "generators": _validate_generators(generators)}
        if shift is not None:
            result["shift"] = _finite_vector(shift, 3, "reduced k-point shift")
        return result
    if mode == "explicit":
        _reject_options(
            mode,
            grid=grid,
            shift=shift,
            spacing=spacing,
            generators=generators,
            npoints=npoints,
            path=path,
        )
        if points is None:
            raise InputError("explicit mode requires --points")
        return {"mode": "explicit", "points": _validate_points(points)}
    _reject_options(
        mode,
        grid=grid,
        shift=shift,
        spacing=spacing,
        generators=generators,
        points=points,
    )
    if npoints is None:
        raise InputError("line mode requires --npoints")
    if isinstance(npoints, bool) or not isinstance(npoints, int):
        raise InputError("k-point npoints must be a positive integer")
    if npoints < 1:
        raise InputError("k-point npoints must be a positive integer")
    if path is None:
        raise InputError("line mode requires --path or --path-file")
    return {
        "mode": "line",
        "npoints": npoints,
        "path": _validate_path_nodes(path),
    }


def _positive_int_vector(value: Sequence[Any], what: str) -> list[int]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence) or len(value) != 3:
        raise InputError(f"{what} must contain exactly three positive integers")
    numbers: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int) or item < 1:
            raise InputError(f"{what} must contain exactly three positive integers")
        numbers.append(item)
    return numbers


def render_fragment(fragment: Mapping[str, Any]) -> str:
    """Render a canonical kpoints mapping as an ARES ``[KPTS]`` fragment."""

    return toml_render.dumps(vocabulary.emit_document({"kpoints": dict(fragment)}))
