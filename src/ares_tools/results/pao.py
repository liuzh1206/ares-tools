"""PAO 文本结果表解析与导出。"""

from __future__ import annotations

import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from ares_tools.core.errors import ArtifactError, FileIOError
from ares_tools.core.schemas import DATASET_SCHEMA, ColumnSpec, Dataset
from ares_tools.results._common import (
    parse_finite_float,
    parse_header_fields,
    parse_int,
)
from ares_tools.results.bands import read as read_bands
from ares_tools.results.bands import to_dataset as bands_to_dataset
from ares_tools.results.dos import read_total as read_dos_total
from ares_tools.results.dos import to_dataset as dos_to_dataset
from ares_tools.results.optics import OPTICS_COMPONENTS

__all__ = [
    "PAO_ALL_PLOT_KINDS",
    "PAO_KIND_ARTIFACTS",
    "PAO_PARAMETERIZED_PLOT_KINDS",
    "PAO_PLOT_KINDS",
    "PaoEpsData",
    "PaoEpsRow",
    "PaoTable",
    "detect_kind",
    "detect_plot_kind",
    "read_dataset",
    "read_pao_eps",
    "read_table",
]

PAO_KIND_ARTIFACTS = {
    "bands": "pao_bands",
    "bands-eigen": "pao_eigen",
    "dos": "pao_dos",
    "pdos": "pao_pdos",
    "pdos-manifest": "pao_pdos_manifest",
    "eps": "pao_eps",
    "sigma": "pao_sigma",
    "derived": "pao_derived",
    "jdos": "pao_jdos",
    "emissivity": "pao_emissivity",
    "emist": "pao_emist",
    "transport": "pao_transport",
    "sigma-dc": "pao_sigma_dc",
    "hall": "pao_hall",
    "nernst": "pao_nernst",
    "mobility": "pao_mobility",
    "pbands": "pao_pbands",
    "bocc": "pao_bocc",
    "berry": "pao_berry",
    "chern": "pao_chern",
    "wilson": "pao_wilson",
    "weyl": "pao_weyl",
    "hall-ac": "pao_hall_ac",
    "polarization": "pao_polarization",
}
PAO_PLOT_KINDS = tuple(kind for kind in PAO_KIND_ARTIFACTS if kind != "pdos-manifest")
PAO_PARAMETERIZED_PLOT_KINDS = ("cond", "linresp")
PAO_ALL_PLOT_KINDS = (*PAO_PLOT_KINDS, *PAO_PARAMETERIZED_PLOT_KINDS)

_MODEL_KINDS = frozenset({"pao-tb", "pao-real-space"})
_SCHEMA_BY_KIND = {
    "pao-eps": (1,),
    "pao-sigma": (1, 2),
    "pao-transport": (2,),
    "pao-pdos": (2,),
    "pao-pdos-manifest": (1,),
}
_DEFAULT_SCHEMAS = (1,)
_EPS_COLUMNS = ("energy_ev",) + tuple(
    f"{part}_{component}" for component in OPTICS_COMPONENTS for part in ("eps1", "eps2")
)


@dataclass(frozen=True)
class PaoTable:
    """One parsed PAO text table."""

    kind: str
    schema: int
    metadata: Mapping[str, object]
    columns: tuple[ColumnSpec, ...]
    rows: tuple[tuple[object, ...], ...]

    def to_dataset(self) -> Dataset:
        return Dataset(
            schema=DATASET_SCHEMA,
            kind=self.kind,
            metadata=self.metadata,
            columns=self.columns,
            rows=self.rows,
        )


@dataclass(frozen=True)
class PaoEpsRow:
    """One energy row of a PAO dielectric table."""

    energy_ev: float
    eps1: tuple[float, ...]
    eps2: tuple[float, ...]


@dataclass(frozen=True)
class PaoEpsData:
    """Parsed PAO dielectric table used by the optics plotter."""

    schema: int
    energy_unit: str
    eta_ev: float | None
    interband: str | None
    grid: str | None
    rows: tuple[PaoEpsRow, ...]


def detect_kind(path: str | Path) -> str:
    """Return the normalized PAO result kind for a file."""

    first = _first_line(path)
    if first.startswith("# ARES bands"):
        return "bands"
    if first.startswith("# ARES eigen"):
        return "bands-eigen"
    if first.startswith("# ARES DOS"):
        return "dos"
    if first.startswith("# ARES pao-pdos-manifest"):
        return "pdos-manifest"
    if first.startswith("# ARES pao-pdos"):
        return "pdos"
    if first.startswith("# ARES pao-"):
        token = first.split()[2]
        if token == "pao-eps":
            return "eps"
        return token
    raise ArtifactError(
        f"unsupported PAO result file: {path}",
        hint="expected an ARES PAO result table",
    )


def detect_plot_kind(path: str | Path) -> str:
    """Return the plot family for a PAO result file."""

    kind = detect_kind(path)
    if kind.startswith("pao-"):
        if kind == "pao-sigma":
            return "sigma-dc" if read_table(path).schema == 2 else "sigma"
        return kind[len("pao-") :]
    return kind


def read_dataset(path: str | Path) -> Dataset:
    """Read any supported PAO text result file as a neutral Dataset."""

    first = _first_line(path)
    if first.startswith("# ARES bands") or first.startswith("# ARES eigen"):
        return bands_to_dataset(read_bands(path))
    if first.startswith("# ARES DOS"):
        return dos_to_dataset(read_dos_total(path))
    if first.startswith("# ARES pao-pdos-manifest"):
        return _read_manifest(Path(path)).to_dataset()
    if first.startswith("# ARES pao-pdos"):
        return _read_pdos(path).to_dataset()
    if first.startswith("# ARES pao-"):
        return read_table(path).to_dataset()
    raise ArtifactError(
        f"unsupported PAO result file: {path}",
        hint="expected an ARES bands/eigen/DOS/PAO table",
    )


def read_table(path: str | Path) -> PaoTable:
    """Read a generic ARES PAO table with a ``# columns:`` header."""

    source = Path(path)
    first = _first_line(source)
    if first.startswith("# ARES pao-pdos") or not first.startswith("# ARES pao-"):
        raise ArtifactError(f"not a generic PAO table: {source}")
    return _read_generic_table(source)


def read_pao_eps(path: str | Path) -> PaoEpsData:
    """Read a ``pao-eps`` table as the component data model used by optics plots."""

    table = read_table(path)
    if table.kind != "pao-eps" or table.schema != 1:
        raise ArtifactError(f"{path}: expected a PAO dielectric schema 1 table")
    if table.metadata.get("energy_unit") != "eV":
        raise ArtifactError(f"{path}: unsupported PAO dielectric energy unit")
    names = tuple(column.name for column in table.columns)
    if names != _EPS_COLUMNS:
        raise ArtifactError(f"{path}: unsupported PAO dielectric column list")
    rows: list[PaoEpsRow] = []
    for row in table.rows:
        if len(row) != len(_EPS_COLUMNS):
            raise ArtifactError(f"{path}: malformed PAO dielectric row")
        energy = _float_value(row[0], path, "energy_ev")
        values = tuple(
            _float_value(value, path, _EPS_COLUMNS[index])
            for index, value in enumerate(row[1:], start=1)
        )
        rows.append(PaoEpsRow(energy_ev=energy, eps1=values[0::2], eps2=values[1::2]))
    eta_raw = table.metadata.get("eta_ev")
    eta = None
    if isinstance(eta_raw, str):
        eta = parse_finite_float(eta_raw, context=f"{path}: eta_ev")
    interband = table.metadata.get("interband")
    grid = table.metadata.get("grid")
    return PaoEpsData(
        schema=table.schema,
        energy_unit=str(table.metadata.get("energy_unit", "")),
        eta_ev=eta,
        interband=interband if isinstance(interband, str) else None,
        grid=grid if isinstance(grid, str) else None,
        rows=tuple(rows),
    )


def _read_generic_table(source: Path) -> PaoTable:
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            first = handle.readline()
            return _parse_generic(first, handle, source)
    except FileNotFoundError as error:
        raise ArtifactError(f"PAO result file not found: {source}") from error
    except UnicodeDecodeError as error:
        raise ArtifactError(f"PAO result file {source} is not valid UTF-8") from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(f"cannot read PAO result file {source}: {detail}") from error


def _parse_generic(
    first: str,
    lines: Iterator[str],
    source: Path,
) -> PaoTable:
    stripped = first.strip()
    if not stripped.startswith("# ARES pao-"):
        raise ArtifactError(f"{source}: expected an ARES PAO table header")
    fields = parse_header_fields(stripped)
    schema = _header_schema(fields, source, kind=stripped.split()[2])
    kind = stripped.split()[2]
    if kind in _MODEL_KINDS:
        raise ArtifactError(f"{source}: {kind} is a model table, not a result table")
    metadata: dict[str, object] = {
        "source_format": "pao",
        "source_schema": schema,
    }
    for key, value in fields.items():
        if key != "schema":
            metadata[key] = value
    columns: tuple[ColumnSpec, ...] | None = None
    rows: list[tuple[object, ...]] = []
    for line_number, line in enumerate(lines, start=2):
        stripped_line = line.strip()
        if columns is None:
            if not stripped_line:
                continue
            if not stripped_line.startswith("#"):
                raise _file_error(source, line_number, "data row before the column header")
            if stripped_line.startswith("# columns:"):
                names = stripped_line[len("# columns:") :].split()
                if not names:
                    raise _file_error(source, line_number, "empty column list")
                columns = tuple(ColumnSpec(name) for name in names)
                continue
            for key, value in parse_header_fields(stripped_line).items():
                metadata[key] = value
            continue
        if not stripped_line or stripped_line.startswith("#"):
            continue
        parts = stripped_line.split()
        if len(parts) != len(columns):
            raise _file_error(
                source,
                line_number,
                f"expected {len(columns)} columns, got {len(parts)}",
            )
        rows.append(tuple(_parse_scalar(part) for part in parts))
    if columns is None:
        raise ArtifactError(f"{source}: missing PAO column header")
    if not rows:
        raise ArtifactError(f"{source}: PAO table has no data rows")
    return PaoTable(
        kind=kind,
        schema=schema,
        metadata=metadata,
        columns=columns,
        rows=tuple(rows),
    )


def _read_pdos(source: Path) -> PaoTable:
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            first = handle.readline()
            stripped = first.strip()
            if not stripped.startswith("# ARES pao-pdos"):
                raise ArtifactError(f"{source}: expected a PAO PDOS header")
            fields = parse_header_fields(stripped)
            schema = _header_schema(fields, source, kind="pao-pdos")
            if schema != 2:
                raise ArtifactError(f"{source}: unsupported PAO PDOS schema {schema}")
            metadata: dict[str, object] = {
                "source_format": "pao",
                "source_schema": schema,
            }
            for key, value in fields.items():
                if key != "schema":
                    metadata[key] = value
            channels: list[dict[str, object]] = []
            columns: tuple[ColumnSpec, ...] | None = None
            rows: list[tuple[object, ...]] = []
            for line_number, line in enumerate(handle, start=2):
                text = line.strip()
                if columns is None:
                    if not text:
                        continue
                    if text.startswith("# curve_index="):
                        channels.append(parse_header_fields(text))
                        continue
                    if text.startswith("# curve_index"):
                        continue
                    if text.startswith("# ") and not text.startswith("# columns:"):
                        names = text[2:].split()
                        if names and names[0] == "energy_ha":
                            columns = _pdos_columns(names, metadata)
                            continue
                    if text.startswith("# columns:"):
                        names = text[len("# columns:") :].split()
                        columns = _pdos_columns(names, metadata)
                        continue
                    for key, value in parse_header_fields(text).items():
                        metadata[key] = value
                    continue
                if not text or text.startswith("#"):
                    continue
                parts = text.split()
                if len(parts) != len(columns):
                    raise _file_error(
                        source,
                        line_number,
                        f"expected {len(columns)} columns, got {len(parts)}",
                    )
                rows.append(tuple(_parse_scalar(part) for part in parts))
    except FileNotFoundError as error:
        raise ArtifactError(f"PAO PDOS file not found: {source}") from error
    except UnicodeDecodeError as error:
        raise ArtifactError(f"PAO PDOS file {source} is not valid UTF-8") from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(f"cannot read PAO PDOS file {source}: {detail}") from error
    if columns is None:
        raise ArtifactError(f"{source}: missing PAO PDOS column header")
    if not rows:
        raise ArtifactError(f"{source}: PAO PDOS file has no data rows")
    metadata["channels"] = channels
    return PaoTable(
        kind="pao-pdos",
        schema=2,
        metadata=metadata,
        columns=columns,
        rows=tuple(rows),
    )


def _pdos_columns(
    names: list[str],
    metadata: Mapping[str, object],
) -> tuple[ColumnSpec, ...]:
    dosage = str(metadata.get("dos_unit", ""))
    columns: list[ColumnSpec] = []
    for name in names:
        if name == "energy_ha":
            unit = "Ha"
        elif name == "energy_ev":
            unit = "eV"
        elif name.startswith("pdos_"):
            unit = dosage or None
        else:
            unit = None
        columns.append(ColumnSpec(name, unit))
    return tuple(columns)


def _read_manifest(source: Path) -> PaoTable:
    try:
        lines = source.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(f"cannot read PAO manifest {source}: {detail}") from error
    if not lines or not lines[0].startswith("# ARES pao-pdos-manifest"):
        raise ArtifactError(f"{source}: expected a PAO PDOS manifest header")
    fields = parse_header_fields(lines[0])
    schema = _header_schema(fields, source, kind="pao-pdos-manifest")
    columns: tuple[ColumnSpec, ...] | None = None
    rows: list[tuple[object, ...]] = []
    for line_number, line in enumerate(lines[1:], start=2):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# column "):
            columns = tuple(ColumnSpec(name) for name in stripped[len("# column ") :].split())
            continue
        if stripped.startswith("#"):
            continue
        if columns is None:
            raise _file_error(source, line_number, "data row before the manifest columns")
        parts = stripped.split()
        if len(parts) != len(columns):
            raise _file_error(
                source,
                line_number,
                f"expected {len(columns)} columns, got {len(parts)}",
            )
        rows.append(tuple(_parse_scalar(part) for part in parts))
    if columns is None:
        raise ArtifactError(f"{source}: missing PAO manifest column header")
    metadata: dict[str, object] = {
        "source_format": "pao",
        "source_schema": schema,
    }
    for key, value in fields.items():
        if key != "schema":
            metadata[key] = value
    return PaoTable(
        kind="pao-pdos-manifest",
        schema=schema,
        metadata=metadata,
        columns=columns,
        rows=tuple(rows),
    )


def _header_schema(
    fields: Mapping[str, str],
    source: Path,
    *,
    kind: str,
) -> int:
    if "schema" not in fields:
        raise ArtifactError(f"{source}: missing schema in PAO header")
    schema = parse_int(fields["schema"], context=f"{source}: schema")
    allowed = _SCHEMA_BY_KIND.get(kind, _DEFAULT_SCHEMAS)
    if schema not in allowed:
        supported = ", ".join(str(value) for value in allowed)
        raise ArtifactError(f"{source}: unsupported {kind} schema {schema}; supported: {supported}")
    return schema


def _first_line(path: str | Path) -> str:
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            return handle.readline().strip()
    except FileNotFoundError as error:
        raise ArtifactError(f"PAO result file not found: {source}") from error
    except UnicodeDecodeError as error:
        raise ArtifactError(f"PAO result file {source} is not valid UTF-8") from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(f"cannot read PAO result file {source}: {detail}") from error


def _parse_scalar(value: str) -> object:
    try:
        return int(value)
    except ValueError:
        pass
    try:
        parsed = float(value)
    except ValueError:
        return value
    if not math.isfinite(parsed):
        raise ArtifactError(f"PAO table contains a non-finite value: {value!r}")
    return parsed


def _float_value(value: object, path: Path, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ArtifactError(f"{path}: {field} must be numeric")
    return float(value)


def _file_error(path: Path, line_number: int, message: str) -> ArtifactError:
    return ArtifactError(f"{path}:{line_number}: {message}")
