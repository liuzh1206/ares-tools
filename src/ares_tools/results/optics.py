"""光学结果（``.optics.dat``）解析与导出。"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from ares_tools.core.errors import ArtifactError, FileIOError
from ares_tools.core.schemas import (
    ARES_OPTICS_SCHEMA,
    DATASET_SCHEMA,
    ColumnSpec,
    Dataset,
)
from ares_tools.core.units import HARTREE_TO_EV
from ares_tools.results._common import (
    parse_finite_float,
    parse_header_fields,
    parse_int,
)

__all__ = ["OPTICS_COMPONENTS", "OpticsData", "OpticsRow", "read", "to_dataset"]

OPTICS_COMPONENTS = ("xx", "yy", "zz", "xy", "xz", "yz")
_COMPONENTS = OPTICS_COMPONENTS
_FILE_COLUMNS = ("energy_ev",) + tuple(
    f"{part}_{component}" for component in _COMPONENTS for part in ("eps1", "eps2")
)
_DATASET_COLUMNS = (ColumnSpec("energy_ev", "eV"),) + tuple(
    ColumnSpec(f"{part}_{component}") for component in _COMPONENTS for part in ("eps1", "eps2")
)


@dataclass(frozen=True)
class OpticsRow:
    """One frequency row of an ARES optics table."""

    energy_ev: float
    eps1: tuple[float, ...]
    eps2: tuple[float, ...]


@dataclass(frozen=True)
class OpticsData:
    """Parsed ARES optics data and header metadata."""

    schema: int
    energy_unit: str
    tensor_order: tuple[str, ...]
    momentum_unit: str
    normalization: str
    broadening_ha: float
    broadening_ev: float
    nspin: int
    num_bands: int
    num_kpoints: int
    static_epsilon: tuple[complex, ...]
    rows: tuple[OpticsRow, ...]


def read(path: str | Path) -> OpticsData:
    """Read an ARES optics schema 1 file."""

    source = Path(path)
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            first = handle.readline()
            stripped_first = first.strip()
            if stripped_first != "# ARES optics" and not stripped_first.startswith(
                "# ARES optics "
            ):
                raise ArtifactError(
                    f"unsupported ARES optics file: {source}",
                    hint="expected a header starting with '# ARES optics'",
                )
            return _parse(first, handle, source)
    except FileNotFoundError as error:
        raise ArtifactError(
            f"optics data file not found: {source}",
            hint="check --file or the report artifact list",
        ) from error
    except UnicodeDecodeError as error:
        raise ArtifactError(
            f"optics data file {source} is not valid UTF-8",
            hint="check that the file was written by ARES",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read optics data file {source}: {detail}",
            hint="check that the file is readable",
        ) from error


def to_dataset(data: OpticsData) -> Dataset:
    """Convert parsed optics data to the neutral Dataset model."""

    metadata = {
        "source_format": "optics",
        "source_schema": data.schema,
        "energy_unit": data.energy_unit,
        "tensor_order": list(data.tensor_order),
        "momentum_unit": data.momentum_unit,
        "normalization": data.normalization,
        "broadening_ha": data.broadening_ha,
        "broadening_ev": data.broadening_ev,
        "nspin": data.nspin,
        "num_bands": data.num_bands,
        "num_kpoints": data.num_kpoints,
        "static_epsilon_real": {
            component: value.real
            for component, value in zip(_COMPONENTS, data.static_epsilon, strict=True)
        },
        "static_epsilon_imag": {
            component: value.imag
            for component, value in zip(_COMPONENTS, data.static_epsilon, strict=True)
        },
    }
    # Keep the column order identical to the native file: eps1/eps2 per component.
    rows = tuple(
        (
            row.energy_ev,
            *tuple(
                value
                for index in range(len(_COMPONENTS))
                for value in (row.eps1[index], row.eps2[index])
            ),
        )
        for row in data.rows
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind="optics",
        metadata=metadata,
        columns=_DATASET_COLUMNS,
        rows=rows,
    )


def _parse(first: str, lines: Iterator[str], path: Path) -> OpticsData:
    fields = parse_header_fields(first)
    if "schema" not in fields:
        raise _file_error(path, 1, "missing schema in header")
    schema = parse_int(fields["schema"], context=f"{path}:1: schema")
    if schema != ARES_OPTICS_SCHEMA:
        raise ArtifactError(
            f"{path}: unsupported ARES optics schema {schema}; supported: {ARES_OPTICS_SCHEMA}"
        )
    if fields.get("energy_unit") != "eV":
        raise _file_error(path, 1, "unsupported or missing energy_unit; expected 'eV'")
    if fields.get("tensor_order") != ",".join(_COMPONENTS):
        raise _file_error(
            path,
            1,
            "unsupported tensor_order; expected 'xx,yy,zz,xy,xz,yz'",
        )

    momentum_unit: str | None = None
    normalization: str | None = None
    broadening_ha: float | None = None
    broadening_ev: float | None = None
    nspin: int | None = None
    num_bands: int | None = None
    num_kpoints: int | None = None
    static_real: tuple[float, ...] | None = None
    static_imag: tuple[float, ...] | None = None
    columns_found = False
    rows: list[OpticsRow] = []

    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if not columns_found:
            if not stripped:
                continue
            if not stripped.startswith("#"):
                raise _file_error(path, line_number, "data row before the column header")
            if stripped.startswith("# columns:"):
                columns = stripped[len("# columns:") :].strip().split()
                if tuple(columns) != _FILE_COLUMNS:
                    raise _file_error(
                        path,
                        line_number,
                        "unsupported optics column list",
                    )
                columns_found = True
                continue
            if stripped.startswith("# static_epsilon_real:"):
                static_real = _parse_static_line(
                    stripped,
                    "# static_epsilon_real:",
                    path,
                    line_number,
                    "static_epsilon_real",
                )
                continue
            if stripped.startswith("# static_epsilon_imag:"):
                static_imag = _parse_static_line(
                    stripped,
                    "# static_epsilon_imag:",
                    path,
                    line_number,
                    "static_epsilon_imag",
                )
                continue
            header_fields = parse_header_fields(stripped)
            if "momentum_unit" in header_fields:
                momentum_unit = header_fields["momentum_unit"]
            if "normalization" in header_fields:
                normalization = header_fields["normalization"]
            if "broadening_ha" in header_fields:
                broadening_ha = parse_finite_float(
                    header_fields["broadening_ha"],
                    context=f"{path}:{line_number}: broadening_ha",
                )
            if "broadening_ev" in header_fields:
                broadening_ev = parse_finite_float(
                    header_fields["broadening_ev"],
                    context=f"{path}:{line_number}: broadening_ev",
                )
            if "nspin" in header_fields:
                nspin = parse_int(
                    header_fields["nspin"],
                    context=f"{path}:{line_number}: nspin",
                )
            if "num_bands" in header_fields:
                num_bands = parse_int(
                    header_fields["num_bands"],
                    context=f"{path}:{line_number}: num_bands",
                )
            if "num_kpoints" in header_fields:
                num_kpoints = parse_int(
                    header_fields["num_kpoints"],
                    context=f"{path}:{line_number}: num_kpoints",
                )
            continue

        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) != len(_FILE_COLUMNS):
            raise _file_error(
                path,
                line_number,
                f"expected {len(_FILE_COLUMNS)} columns, got {len(parts)}",
            )
        energy = parse_finite_float(parts[0], context=f"{path}:{line_number}: energy_ev")
        values = tuple(
            parse_finite_float(value, context=f"{path}:{line_number}: {_FILE_COLUMNS[index]}")
            for index, value in enumerate(parts[1:], start=1)
        )
        if rows:
            if energy <= rows[-1].energy_ev:
                raise _file_error(path, line_number, "optics energies must strictly increase")
        elif energy != 0.0:
            raise _file_error(path, line_number, "optics table must start at zero energy")
        rows.append(
            OpticsRow(
                energy_ev=energy,
                eps1=values[0::2],
                eps2=values[1::2],
            )
        )

    if not columns_found:
        raise ArtifactError(f"{path}: missing optics column header")
    if not rows:
        raise ArtifactError(f"{path}: optics file has no data rows")
    if momentum_unit is None or normalization is None:
        raise ArtifactError(
            f"{path}: missing current optics header; "
            "rerun optics from a converged electronic state",
            hint="files without momentum_unit/normalization are legacy output",
        )
    if momentum_unit != "bohr^-1" or normalization != "cartesian":
        raise ArtifactError(f"{path}: unsupported optics momentum/normalization metadata")
    if broadening_ha is None or broadening_ev is None:
        raise ArtifactError(f"{path}: missing broadening metadata")
    if broadening_ha <= 0.0 or broadening_ev <= 0.0:
        raise ArtifactError(f"{path}: optics broadening must be positive")
    if not math.isclose(
        broadening_ev,
        broadening_ha * HARTREE_TO_EV,
        rel_tol=1e-9,
        abs_tol=1e-12,
    ):
        raise ArtifactError(f"{path}: broadening_ha and broadening_ev disagree")
    if nspin not in (1, 2):
        raise ArtifactError(f"{path}: optics nspin must be 1 or 2")
    if num_bands is None or num_bands < 1:
        raise ArtifactError(f"{path}: optics num_bands must be positive")
    if num_kpoints is None or num_kpoints < 1:
        raise ArtifactError(f"{path}: optics num_kpoints must be positive")
    if static_real is None or static_imag is None:
        raise ArtifactError(f"{path}: missing static epsilon metadata")

    static_epsilon = tuple(
        complex(real, imag) for real, imag in zip(static_real, static_imag, strict=True)
    )
    first_row = rows[0]
    for component, expected in enumerate(static_epsilon):
        if not math.isclose(
            first_row.eps1[component],
            expected.real,
            rel_tol=1e-9,
            abs_tol=1e-12,
        ) or not math.isclose(
            first_row.eps2[component],
            expected.imag,
            rel_tol=1e-9,
            abs_tol=1e-12,
        ):
            raise ArtifactError(f"{path}: zero-frequency optics row disagrees with static epsilon")

    return OpticsData(
        schema=schema,
        energy_unit="eV",
        tensor_order=_COMPONENTS,
        momentum_unit=momentum_unit,
        normalization=normalization,
        broadening_ha=broadening_ha,
        broadening_ev=broadening_ev,
        nspin=nspin,
        num_bands=num_bands,
        num_kpoints=num_kpoints,
        static_epsilon=static_epsilon,
        rows=tuple(rows),
    )


def _parse_static_line(
    line: str,
    prefix: str,
    path: Path,
    line_number: int,
    field: str,
) -> tuple[float, ...]:
    values: dict[str, float] = {}
    for token in line[len(prefix) :].strip().split():
        if "=" not in token:
            raise _file_error(path, line_number, f"malformed {field} entry {token!r}")
        component, raw = token.split("=", 1)
        values[component] = parse_finite_float(
            raw,
            context=f"{path}:{line_number}: {field}.{component}",
        )
    if set(values) != set(_COMPONENTS):
        raise _file_error(
            path,
            line_number,
            f"{field} must define {', '.join(_COMPONENTS)}",
        )
    return tuple(values[component] for component in _COMPONENTS)


def _file_error(path: Path, line_number: int, message: str) -> ArtifactError:
    return ArtifactError(f"{path}:{line_number}: {message}")
