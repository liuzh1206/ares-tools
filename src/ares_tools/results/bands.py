"""能带/本征值解析与导出，只做读取、筛选和导出。"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

from ares_tools.core.errors import ArtifactError, FileIOError, InputError
from ares_tools.core.schemas import (
    ARES_BANDS_SCHEMAS,
    ARES_EIGEN_SCHEMA,
    DATASET_SCHEMA,
    ColumnSpec,
    Dataset,
)
from ares_tools.core.units import HARTREE_TO_EV
from ares_tools.results._common import (
    parse_finite_float,
    parse_header_fields,
    parse_int,
    parse_optional_bool,
    parse_optional_float,
    parse_optional_int,
)

__all__ = [
    "BandData",
    "BandNode",
    "BandRow",
    "EigenData",
    "EigenRow",
    "filter",
    "read",
    "to_dataset",
    "to_wide_dataset",
]

_EIGEN_FILE_COLUMNS = (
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
)
_BANDS_FILE_COLUMNS = {
    1: (
        "k_index",
        "path_coordinate",
        "kx",
        "ky",
        "kz",
        "band_index",
        "eigenvalue_ha",
        "eigenvalue_ev",
    ),
    2: (
        "k_index",
        "path_coordinate",
        "kx",
        "ky",
        "kz",
        "band_index",
        "eigenvalue_ha",
        "eigenvalue_ev",
        "spin",
    ),
}
_EIGEN_COLUMNS = (
    ColumnSpec("spin"),
    ColumnSpec("k_index"),
    ColumnSpec("kx", "crystal"),
    ColumnSpec("ky", "crystal"),
    ColumnSpec("kz", "crystal"),
    ColumnSpec("k_weight"),
    ColumnSpec("band_index"),
    ColumnSpec("eigenvalue_ha", "Ha"),
    ColumnSpec("eigenvalue_ev", "eV"),
    ColumnSpec("weighted_occupation"),
)
_BANDS_COLUMNS = (
    ColumnSpec("k_index"),
    ColumnSpec("path_coordinate", "crystal"),
    ColumnSpec("kx", "crystal"),
    ColumnSpec("ky", "crystal"),
    ColumnSpec("kz", "crystal"),
    ColumnSpec("band_index"),
    ColumnSpec("eigenvalue_ha", "Ha"),
    ColumnSpec("eigenvalue_ev", "eV"),
    ColumnSpec("spin"),
)
_NODE_LINE_ERROR = (
    "malformed node line; expected '# node<TAB>index<TAB>label' or '# node index [label]'"
)


@dataclass(frozen=True)
class EigenRow:
    """One row of an ARES eigen table."""

    spin: int
    k_index: int
    kx: float
    ky: float
    kz: float
    k_weight: float | None
    band_index: int
    eigenvalue_ha: float
    eigenvalue_ev: float
    weighted_occupation: float | None


@dataclass(frozen=True)
class BandRow:
    """One row of an ARES band-path table."""

    spin: int
    k_index: int
    path_coordinate: float
    kx: float
    ky: float
    kz: float
    band_index: int
    eigenvalue_ha: float
    eigenvalue_ev: float


@dataclass(frozen=True)
class BandNode:
    """One declared high-symmetry node on a band path."""

    k_index: int
    label: str | None


@dataclass(frozen=True)
class EigenData:
    """Parsed ARES eigen data and metadata."""

    schema: int
    calculation: str | None
    scf_iteration: int | None
    ionic_evaluation: int | None
    scf_converged: bool | None
    fermi_energy_ha: float | None
    fermi_energy_ev: float | None
    fermi_up_ha: float | None
    fermi_down_ha: float | None
    nspin: int | None
    noncolin: bool | None
    npol: int | None
    lspinorb: bool | None
    occupation_convention: str | None
    rows: tuple[EigenRow, ...]


@dataclass(frozen=True)
class BandData:
    """Parsed ARES band-path data and metadata."""

    schema: int
    fermi_energy_ha: float | None
    fermi_up_ha: float | None
    fermi_down_ha: float | None
    nodes: tuple[BandNode, ...]
    rows: tuple[BandRow, ...]


def read(path: str | Path) -> EigenData | BandData:
    """Read an ARES eigen or band-path file, detecting the table by its first line."""

    source = Path(path)
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            first = handle.readline()
            if first.startswith("# ARES eigen"):
                return _parse_eigen(first, handle, source)
            if first.startswith("# ARES bands"):
                return _parse_bands(first, handle, source)
    except FileNotFoundError as error:
        raise ArtifactError(
            f"bands/eigen data file not found: {source}",
            hint="check --file or the report artifact list",
        ) from error
    except UnicodeDecodeError as error:
        raise ArtifactError(
            f"bands/eigen data file {source} is not valid UTF-8",
            hint="check that the file was written by ARES",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read bands/eigen data file {source}: {detail}",
            hint="check that the file is readable",
        ) from error

    raise ArtifactError(
        f"unsupported ARES bands/eigen file: {source}",
        hint="expected a header starting with '# ARES eigen' or '# ARES bands'",
    )


def filter(
    data: EigenData | BandData,
    *,
    spin: int | None = None,
    band_min: int | None = None,
    band_max: int | None = None,
    energy_min: float | None = None,
    energy_max: float | None = None,
    energy_unit: str | None = None,
) -> EigenData | BandData:
    """Filter rows by spin, inclusive band range, and inclusive energy window."""

    _validate_filters(
        spin=spin,
        band_min=band_min,
        band_max=band_max,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=energy_unit,
    )
    if (
        spin is None
        and band_min is None
        and band_max is None
        and energy_min is None
        and energy_max is None
    ):
        return data

    rows = tuple(
        row
        for row in data.rows
        if _row_matches(
            row,
            spin=spin,
            band_min=band_min,
            band_max=band_max,
            energy_min=energy_min,
            energy_max=energy_max,
            energy_unit=energy_unit,
        )
    )
    if not rows:
        raise InputError(
            "no rows match the selected filters",
            hint="widen --band-range/--energy-window or use --spin all",
        )
    return replace(data, rows=rows)


def to_dataset(data: EigenData | BandData) -> Dataset:
    """Convert parsed eigen or band data to the neutral Dataset model."""

    spin_channels = sorted({row.spin for row in data.rows})
    if isinstance(data, EigenData):
        metadata = {
            "source_format": "eigen",
            "source_schema": data.schema,
            "energy_units": ["Ha", "eV"],
            "k_coordinate": "crystal",
            "spin_channels": spin_channels,
            "nspin": data.nspin,
            "calculation": data.calculation,
            "scf_iteration": data.scf_iteration,
            "ionic_evaluation": data.ionic_evaluation,
            "scf_converged": data.scf_converged,
            "fermi_energy_ha": data.fermi_energy_ha,
            "fermi_energy_ev": data.fermi_energy_ev,
            "fermi_up_ha": data.fermi_up_ha,
            "fermi_down_ha": data.fermi_down_ha,
            "noncolin": data.noncolin,
            "npol": data.npol,
            "lspinorb": data.lspinorb,
            "occupation_convention": data.occupation_convention,
        }
        rows = tuple(
            (
                row.spin,
                row.k_index,
                row.kx,
                row.ky,
                row.kz,
                row.k_weight,
                row.band_index,
                row.eigenvalue_ha,
                row.eigenvalue_ev,
                row.weighted_occupation,
            )
            for row in data.rows
        )
        return Dataset(
            schema=DATASET_SCHEMA,
            kind="eigen",
            metadata=metadata,
            columns=_EIGEN_COLUMNS,
            rows=rows,
        )

    metadata = {
        "source_format": "bands",
        "source_schema": data.schema,
        "energy_units": ["Ha", "eV"],
        "k_coordinate": "crystal",
        "spin_channels": spin_channels,
        "nspin": 1 if data.schema == 1 else 2,
        "fermi_energy_ha": data.fermi_energy_ha,
        "fermi_up_ha": data.fermi_up_ha,
        "fermi_down_ha": data.fermi_down_ha,
        "nodes": [{"k_index": node.k_index, "label": node.label} for node in data.nodes],
    }
    rows = tuple(
        (
            row.k_index,
            row.path_coordinate,
            row.kx,
            row.ky,
            row.kz,
            row.band_index,
            row.eigenvalue_ha,
            row.eigenvalue_ev,
            row.spin,
        )
        for row in data.rows
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind="bands",
        metadata=metadata,
        columns=_BANDS_COLUMNS,
        rows=rows,
    )


def to_wide_dataset(
    data: EigenData | BandData,
    *,
    relative_to_fermi: bool = False,
    fermi_energy_ev: float | None = None,
) -> Dataset:
    """Convert band data to one row per k point with one column per band."""

    if not data.rows:
        raise InputError("cannot export empty band data")
    fermi = fermi_energy_ev if fermi_energy_ev is not None else _scalar_fermi_energy_ev(data)
    if relative_to_fermi and fermi is None:
        raise InputError("cannot shift bands relative to Fermi: no Fermi energy is available")

    spins = sorted({row.spin for row in data.rows})
    band_ids = sorted({row.band_index for row in data.rows})
    include_spin = len(spins) > 1
    columns: list[ColumnSpec] = [
        ColumnSpec("kline", "crystal" if isinstance(data, BandData) else None)
    ]
    for band in band_ids:
        for spin in spins:
            name = f"band{band}" if not include_spin else f"band{band}_{_spin_suffix(spin)}"
            columns.append(ColumnSpec(name, "eV"))

    values_by_k: dict[int, dict[str, object]] = {}
    for row in data.rows:
        kline: object = row.path_coordinate if isinstance(data, BandData) else row.k_index
        group = values_by_k.setdefault(row.k_index, {"kline": kline})
        value = row.eigenvalue_ev
        if relative_to_fermi:
            value -= fermi
        name = (
            f"band{row.band_index}"
            if not include_spin
            else f"band{row.band_index}_{_spin_suffix(row.spin)}"
        )
        group[name] = value

    rows = tuple(
        (values_by_k[k]["kline"], *(values_by_k[k].get(column.name) for column in columns[1:]))
        for k in sorted(values_by_k)
    )
    long = to_dataset(data)
    metadata = dict(long.metadata)
    metadata.update(
        {
            "layout": "wide",
            "energy_reference": "fermi" if relative_to_fermi else "absolute",
            "energy_unit": "eV",
            "kline": "path_coordinate" if isinstance(data, BandData) else "k_index",
            "fermi_energy_ev": fermi if relative_to_fermi else None,
        }
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind=long.kind,
        metadata=metadata,
        columns=tuple(columns),
        rows=rows,
    )


def _scalar_fermi_energy_ev(data: EigenData | BandData) -> float | None:
    if isinstance(data, EigenData):
        if data.fermi_energy_ev is not None:
            return data.fermi_energy_ev
        if data.fermi_energy_ha is not None:
            return data.fermi_energy_ha * HARTREE_TO_EV
        return None
    if data.fermi_energy_ha is not None:
        return data.fermi_energy_ha * HARTREE_TO_EV
    if data.fermi_up_ha is not None and data.fermi_down_ha is not None:
        return (data.fermi_up_ha + data.fermi_down_ha) / 2 * HARTREE_TO_EV
    return None


def _spin_suffix(spin: int) -> str:
    if spin == 1:
        return "up"
    if spin == 2:
        return "down"
    return f"spin{spin}"


def _parse_eigen(first: str, lines: Iterator[str], path: Path) -> EigenData:
    schema = _parse_first_header(
        first,
        path=path,
        kind="eigen",
        allowed_schemas=(ARES_EIGEN_SCHEMA,),
    )
    calculation: str | None = None
    scf_iteration: int | None = None
    ionic_evaluation: int | None = None
    scf_converged: bool | None = None
    fermi_energy_ha: float | None = None
    fermi_energy_ev: float | None = None
    fermi_up_ha: float | None = None
    fermi_down_ha: float | None = None
    nspin: int | None = None
    noncolin: bool | None = None
    npol: int | None = None
    lspinorb: bool | None = None
    occupation_convention: str | None = None
    rows: list[EigenRow] = []
    columns_found = False

    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if not columns_found:
            if not stripped:
                continue
            if not stripped.startswith("#"):
                raise _file_error(path, line_number, "data row before the column header")
            columns = stripped[1:].split()
            if tuple(columns) == _EIGEN_FILE_COLUMNS:
                columns_found = True
                continue
            fields = parse_header_fields(stripped)
            if "calculation" in fields:
                calculation = _optional_text(fields["calculation"])
            if "scf_iteration" in fields:
                scf_iteration = parse_optional_int(
                    fields["scf_iteration"],
                    context=f"{path}:{line_number}: scf_iteration",
                )
            if "ionic_evaluation" in fields:
                ionic_evaluation = parse_optional_int(
                    fields["ionic_evaluation"],
                    context=f"{path}:{line_number}: ionic_evaluation",
                )
            if "scf_converged" in fields:
                scf_converged = parse_optional_bool(
                    fields["scf_converged"],
                    context=f"{path}:{line_number}: scf_converged",
                )
            if "fermi_energy_ha" in fields:
                fermi_energy_ha = parse_optional_float(
                    fields["fermi_energy_ha"],
                    context=f"{path}:{line_number}: fermi_energy_ha",
                )
            if "fermi_energy_ev" in fields:
                fermi_energy_ev = parse_optional_float(
                    fields["fermi_energy_ev"],
                    context=f"{path}:{line_number}: fermi_energy_ev",
                )
            if "fermi_up_ha" in fields:
                fermi_up_ha = parse_optional_float(
                    fields["fermi_up_ha"],
                    context=f"{path}:{line_number}: fermi_up_ha",
                )
            if "fermi_down_ha" in fields:
                fermi_down_ha = parse_optional_float(
                    fields["fermi_down_ha"],
                    context=f"{path}:{line_number}: fermi_down_ha",
                )
            if "nspin" in fields:
                nspin = parse_optional_int(
                    fields["nspin"],
                    context=f"{path}:{line_number}: nspin",
                )
            if "noncolin" in fields:
                noncolin = parse_optional_bool(
                    fields["noncolin"],
                    context=f"{path}:{line_number}: noncolin",
                )
            if "npol" in fields:
                npol = parse_optional_int(
                    fields["npol"],
                    context=f"{path}:{line_number}: npol",
                )
            if "lspinorb" in fields:
                lspinorb = parse_optional_bool(
                    fields["lspinorb"],
                    context=f"{path}:{line_number}: lspinorb",
                )
            if "occupation_convention" in fields:
                occupation_convention = _optional_text(fields["occupation_convention"])
            continue

        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) != len(_EIGEN_FILE_COLUMNS):
            raise _file_error(
                path,
                line_number,
                f"expected {len(_EIGEN_FILE_COLUMNS)} columns, got {len(parts)}",
            )
        spin = _parse_positive_int(parts[0], path, line_number, "spin")
        k_index = _parse_positive_int(parts[1], path, line_number, "k_index")
        kx = parse_finite_float(parts[2], context=f"{path}:{line_number}: kx")
        ky = parse_finite_float(parts[3], context=f"{path}:{line_number}: ky")
        kz = parse_finite_float(parts[4], context=f"{path}:{line_number}: kz")
        k_weight = parse_optional_float(
            parts[5],
            context=f"{path}:{line_number}: k_weight",
        )
        if k_weight is not None and k_weight < 0.0:
            raise _file_error(path, line_number, "k_weight must be non-negative")
        band_index = _parse_positive_int(parts[6], path, line_number, "band_index")
        eigenvalue_ha = parse_finite_float(
            parts[7],
            context=f"{path}:{line_number}: eigenvalue_ha",
        )
        eigenvalue_ev = parse_finite_float(
            parts[8],
            context=f"{path}:{line_number}: eigenvalue_ev",
        )
        weighted_occupation = parse_optional_float(
            parts[9],
            context=f"{path}:{line_number}: weighted_occupation",
        )
        rows.append(
            EigenRow(
                spin=spin,
                k_index=k_index,
                kx=kx,
                ky=ky,
                kz=kz,
                k_weight=k_weight,
                band_index=band_index,
                eigenvalue_ha=eigenvalue_ha,
                eigenvalue_ev=eigenvalue_ev,
                weighted_occupation=weighted_occupation,
            )
        )

    if not columns_found:
        raise ArtifactError(f"{path}: missing eigen column header")
    if not rows:
        raise ArtifactError(f"{path}: eigen file has no data rows")
    return EigenData(
        schema=schema,
        calculation=calculation,
        scf_iteration=scf_iteration,
        ionic_evaluation=ionic_evaluation,
        scf_converged=scf_converged,
        fermi_energy_ha=fermi_energy_ha,
        fermi_energy_ev=fermi_energy_ev,
        fermi_up_ha=fermi_up_ha,
        fermi_down_ha=fermi_down_ha,
        nspin=nspin,
        noncolin=noncolin,
        npol=npol,
        lspinorb=lspinorb,
        occupation_convention=occupation_convention,
        rows=tuple(rows),
    )


def _parse_bands(first: str, lines: Iterator[str], path: Path) -> BandData:
    schema = _parse_first_header(
        first,
        path=path,
        kind="bands",
        allowed_schemas=ARES_BANDS_SCHEMAS,
    )
    file_columns = _BANDS_FILE_COLUMNS[schema]
    fermi_energy_ha: float | None = None
    fermi_up_ha: float | None = None
    fermi_down_ha: float | None = None
    nodes: list[BandNode] = []
    rows: list[BandRow] = []
    columns_found = False

    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if not columns_found:
            if not stripped:
                continue
            if not stripped.startswith("#"):
                raise _file_error(path, line_number, "data row before the column header")
            columns = stripped[1:].split()
            if tuple(columns) == file_columns:
                columns_found = True
                continue
            if stripped.startswith("# node"):
                nodes.append(_parse_node(line.rstrip("\r\n").lstrip(), path, line_number))
                continue
            fields = parse_header_fields(stripped)
            if "fermi_energy_ha" in fields:
                fermi_energy_ha = parse_optional_float(
                    fields["fermi_energy_ha"],
                    context=f"{path}:{line_number}: fermi_energy_ha",
                )
            if "fermi_up_ha" in fields:
                fermi_up_ha = parse_optional_float(
                    fields["fermi_up_ha"],
                    context=f"{path}:{line_number}: fermi_up_ha",
                )
            if "fermi_down_ha" in fields:
                fermi_down_ha = parse_optional_float(
                    fields["fermi_down_ha"],
                    context=f"{path}:{line_number}: fermi_down_ha",
                )
            continue

        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) != len(file_columns):
            raise _file_error(
                path,
                line_number,
                f"expected {len(file_columns)} columns, got {len(parts)}",
            )
        k_index = _parse_positive_int(parts[0], path, line_number, "k_index")
        path_coordinate = parse_finite_float(
            parts[1],
            context=f"{path}:{line_number}: path_coordinate",
        )
        kx = parse_finite_float(parts[2], context=f"{path}:{line_number}: kx")
        ky = parse_finite_float(parts[3], context=f"{path}:{line_number}: ky")
        kz = parse_finite_float(parts[4], context=f"{path}:{line_number}: kz")
        band_index = _parse_positive_int(parts[5], path, line_number, "band_index")
        eigenvalue_ha = parse_finite_float(
            parts[6],
            context=f"{path}:{line_number}: eigenvalue_ha",
        )
        eigenvalue_ev = parse_finite_float(
            parts[7],
            context=f"{path}:{line_number}: eigenvalue_ev",
        )
        if schema == 1:
            spin = 1
        else:
            spin = parse_int(parts[8], context=f"{path}:{line_number}: spin")
            if spin not in (1, 2):
                raise _file_error(path, line_number, "spin must be 1 or 2 for bands schema 2")
        rows.append(
            BandRow(
                spin=spin,
                k_index=k_index,
                path_coordinate=path_coordinate,
                kx=kx,
                ky=ky,
                kz=kz,
                band_index=band_index,
                eigenvalue_ha=eigenvalue_ha,
                eigenvalue_ev=eigenvalue_ev,
            )
        )

    if not columns_found:
        raise ArtifactError(f"{path}: missing bands column header")
    if not rows:
        raise ArtifactError(f"{path}: bands file has no data rows")
    max_k_index = max(row.k_index for row in rows)
    for node in nodes:
        if not 1 <= node.k_index <= max_k_index:
            raise ArtifactError(
                f"{path}: band node k_index {node.k_index} is outside 1..{max_k_index}"
            )
    return BandData(
        schema=schema,
        fermi_energy_ha=fermi_energy_ha,
        fermi_up_ha=fermi_up_ha,
        fermi_down_ha=fermi_down_ha,
        nodes=tuple(nodes),
        rows=tuple(rows),
    )


def _parse_first_header(
    first: str,
    *,
    path: Path,
    kind: str,
    allowed_schemas: tuple[int, ...],
) -> int:
    line = first.strip()
    marker = f"# ARES {kind}"
    if not line.startswith(marker + " "):
        raise _file_error(path, 1, f"expected header starting with {marker!r}")
    fields = parse_header_fields(line)
    if "schema" not in fields:
        raise _file_error(path, 1, "missing schema in header")
    schema = parse_int(fields["schema"], context=f"{path}:1: schema")
    if schema not in allowed_schemas:
        supported = ", ".join(str(value) for value in allowed_schemas)
        raise ArtifactError(
            f"{path}: unsupported ARES {kind} schema {schema}; supported: {supported}"
        )
    if fields.get("energy_units") != "Ha,eV":
        raise _file_error(path, 1, "unsupported or missing energy_units; expected 'Ha,eV'")
    if fields.get("k_coordinate") != "crystal":
        raise _file_error(path, 1, "unsupported or missing k_coordinate; expected 'crystal'")
    if kind == "eigen" and fields.get("missing") != "unavailable":
        raise _file_error(path, 1, "unsupported or missing missing-value marker")
    return schema


def _parse_node(line: str, path: Path, line_number: int) -> BandNode:
    text = line.rstrip("\r\n")
    label: str | None
    if "\t" in text:
        parts = text.split("\t")
        if len(parts) not in (2, 3) or parts[0] != "# node":
            raise _file_error(
                path,
                line_number,
                _NODE_LINE_ERROR,
            )
        index_text = parts[1]
        label = parts[2] if len(parts) == 3 and parts[2] else None
    else:
        stripped = text.lstrip()
        if not stripped.startswith("# node"):
            raise _file_error(
                path,
                line_number,
                _NODE_LINE_ERROR,
            )
        fields = stripped[len("# node") :].split(maxsplit=1)
        if not fields:
            raise _file_error(
                path,
                line_number,
                _NODE_LINE_ERROR,
            )
        index_text = fields[0]
        label = fields[1] if len(fields) == 2 else None
    if label is not None:
        label = label or None
    if not index_text:
        raise _file_error(
            path,
            line_number,
            _NODE_LINE_ERROR,
        )
    k_index = _parse_positive_int(index_text, path, line_number, "node k_index")
    return BandNode(k_index=k_index, label=label)


def _parse_positive_int(value: str, path: Path, line_number: int, field: str) -> int:
    parsed = parse_int(value, context=f"{path}:{line_number}: {field}")
    if parsed < 1:
        raise _file_error(path, line_number, f"{field} must be at least 1")
    return parsed


def _validate_filters(
    *,
    spin: int | None,
    band_min: int | None,
    band_max: int | None,
    energy_min: float | None,
    energy_max: float | None,
    energy_unit: str | None,
) -> None:
    if spin is not None:
        if isinstance(spin, bool) or not isinstance(spin, int) or spin < 1:
            raise InputError("spin filter must be a positive ARES spin number")
    for value, name in ((band_min, "band_min"), (band_max, "band_max")):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value < 1
        ):
            raise InputError(f"{name} must be a positive integer")
    if band_min is not None and band_max is not None and band_min > band_max:
        raise InputError("band_min must not be greater than band_max")

    has_energy_filter = energy_min is not None or energy_max is not None
    if energy_unit is not None and energy_unit not in {"ha", "ev"}:
        raise InputError("energy_unit must be 'ha' or 'ev'")
    if has_energy_filter and energy_unit is None:
        raise InputError("energy window requires energy_unit ('ha' or 'ev')")
    if energy_unit is not None and not has_energy_filter:
        raise InputError("energy_unit requires an energy window")
    for value, name in ((energy_min, "energy_min"), (energy_max, "energy_max")):
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise InputError(f"{name} must be a finite number")
            if not math.isfinite(float(value)):
                raise InputError(f"{name} must be a finite number")
    if energy_min is not None and energy_max is not None and energy_min > energy_max:
        raise InputError("energy_min must not be greater than energy_max")


def _row_matches(
    row: EigenRow | BandRow,
    *,
    spin: int | None,
    band_min: int | None,
    band_max: int | None,
    energy_min: float | None,
    energy_max: float | None,
    energy_unit: str | None,
) -> bool:
    if spin is not None and row.spin != spin:
        return False
    if band_min is not None and row.band_index < band_min:
        return False
    if band_max is not None and row.band_index > band_max:
        return False
    energy = row.eigenvalue_ha if energy_unit == "ha" else row.eigenvalue_ev
    if energy_min is not None and energy < energy_min:
        return False
    if energy_max is not None and energy > energy_max:
        return False
    return True


def _optional_text(value: str) -> str | None:
    return None if value == "unavailable" else value


def _file_error(path: Path, line_number: int, message: str) -> ArtifactError:
    return ArtifactError(f"{path}:{line_number}: {message}")
