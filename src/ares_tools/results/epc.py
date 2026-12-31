"""ARES-EPC 文本和 YAML 结果解析与导出。"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from ares_tools.core.errors import ArtifactError, FileIOError
from ares_tools.core.schemas import DATASET_SCHEMA, ColumnSpec, Dataset
from ares_tools.results._common import parse_finite_float
from ares_tools.results._yaml import parse_dat_frontmatter, parse_yaml

__all__ = [
    "EPC_FIXED_FILES",
    "EPC_ARTIFACT_NAMES",
    "EPC_KIND_ARTIFACTS",
    "EPC_PLOT_KINDS",
    "Alpha2fBlock",
    "Alpha2fData",
    "EpcTable",
    "PhononDosData",
    "PhononSpectrumData",
    "PhononThermalData",
    "detect_kind",
    "read_alpha2f",
    "read_dataset",
    "read_phonon_dos",
    "read_phonon_spectrum",
    "read_phonon_thermal",
    "read_table",
]

EPC_KIND_ARTIFACTS = {
    "phonon-spectrum": "epc_phonon_spectrum",
    "phonon-spectrum-connected": "epc_phonon_spectrum_connected",
    "phonon-dos": "epc_phonon_dos",
    "phonon-dos-projected": "epc_phonon_dos_projected",
    "phonon-thermal": "epc_phonon_thermal",
    "alpha2f": "epc_alpha2f",
    "total-lambda": "epc_total_lambda",
    "mode-coupling": "epc_mode_coupling",
    "electron-self-energy": "epc_electron_self_energy",
    "sc-mad": "epc_sc_mad",
    "sc-mcmillan": "epc_sc_mcmillan",
    "sc-eliashberg": "epc_sc_eliashberg",
    "sc-eliashberg-search": "epc_sc_eliashberg_search",
    "sc-eliashberg-gap": "epc_sc_eliashberg_gap",
}
EPC_FIXED_FILES = {
    "epc_phonon_spectrum": "phonon_spectrum.dat",
    "epc_phonon_spectrum_connected": "phonon_spectrum_connected.dat",
    "epc_phonon_dos": "phonon_dos.dat",
    "epc_phonon_dos_projected": "phonon_dos_projected.dat",
    "epc_phonon_thermal": "phonon_thermal.yaml",
    "epc_alpha2f": "elph_alpha2f.dat",
    "epc_total_lambda": "elph_total_lambda.yaml",
    "epc_mode_coupling": "elph_phonon_mode_coupling.dat",
    "epc_electron_self_energy": "elph_electron_self_energy.dat",
    "epc_sc_mad": "sc_mad_tc.yaml",
    "epc_sc_mcmillan": "sc_mcmillan_tc.yaml",
    "epc_sc_eliashberg": "sc_eliashberg_tc.yaml",
    "epc_sc_eliashberg_search": "sc_eliashberg_tc_search.dat",
    "epc_sc_eliashberg_gap": "sc_eliashberg_gap_t.dat",
}
EPC_ARTIFACT_NAMES = {
    "epc_phonon_spectrum": "phonon_spectrum",
    "epc_phonon_spectrum_connected": "phonon_spectrum_connected",
    "epc_phonon_dos": "phonon_dos",
    "epc_phonon_dos_projected": "phonon_dos_projected",
    "epc_phonon_thermal": "phonon_thermal",
    "epc_alpha2f": "elph_alpha2f",
    "epc_total_lambda": "elph_total_lambda",
    "epc_mode_coupling": "elph_phonon_mode_coupling",
    "epc_electron_self_energy": "elph_electron_self_energy",
    "epc_sc_mad": "sc_tc",
    "epc_sc_mcmillan": "sc_tc",
    "epc_sc_eliashberg": "sc_eliashberg_tc",
    "epc_sc_eliashberg_search": "sc_eliashberg_tc_search",
    "epc_sc_eliashberg_gap": "sc_eliashberg_gap_t",
}
EPC_PLOT_KINDS = tuple(EPC_KIND_ARTIFACTS)

_ARTIFACT_TO_KIND = {
    document_artifact: kind
    for kind, artifact_kind in EPC_KIND_ARTIFACTS.items()
    for document_artifact in (EPC_ARTIFACT_NAMES[artifact_kind],)
    if EPC_ARTIFACT_NAMES[artifact_kind] != "sc_tc"
}
_KNOWN_ARTIFACTS = frozenset(EPC_ARTIFACT_NAMES.values())
_SC_TC_METHODS = {"MAD": "sc-mad", "McMillan": "sc-mcmillan"}
_UNIT_ALIASES = {
    "broadening_ev": "broadening",
    "omega_thz": "omega",
    "freq_thz": "freq",
    "temperature_k": "temperature",
    "fermi_energy_ev": "fermi_energy",
}
_STRING_COLUMNS = frozenset({"status"})


@dataclass(frozen=True)
class EpcTable:
    """One parsed ARES-EPC result table."""

    artifact: str
    schema: int
    metadata: Mapping[str, object]
    columns: tuple[ColumnSpec, ...]
    rows: tuple[tuple[object, ...], ...]

    def to_dataset(self) -> Dataset:
        return Dataset(
            schema=DATASET_SCHEMA,
            kind=self.artifact,
            metadata=self.metadata,
            columns=self.columns,
            rows=self.rows,
        )


@dataclass(frozen=True)
class PhononSpectrumData:
    """Phonon dispersion data along a path."""

    labels: tuple[str, ...]
    counts: tuple[int, ...]
    distance: tuple[float, ...]
    points: tuple[tuple[float, float, float], ...]
    frequencies: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class PhononDosData:
    """Phonon density of states."""

    frequency_thz: tuple[float, ...]
    total: tuple[float, ...]
    cartesian: tuple[tuple[str, tuple[float, ...]], ...]
    projected: tuple[tuple[str, tuple[float, ...]], ...] = ()


@dataclass(frozen=True)
class PhononThermalData:
    """Harmonic thermodynamic properties."""

    temperatures: tuple[float, ...]
    free_energy: tuple[float, ...]
    entropy: tuple[float, ...]
    heat_capacity: tuple[float, ...]
    zero_point_energy_ev: float | None


@dataclass(frozen=True)
class Alpha2fBlock:
    """One temperature/broadening block of an alpha2F table."""

    temperature_k: float
    broadening_ev: float
    omega_thz: tuple[float, ...]
    alpha2f: tuple[float, ...]
    lambda_cum: tuple[float, ...]


@dataclass(frozen=True)
class Alpha2fData:
    """Parsed alpha2F blocks."""

    method: str
    blocks: tuple[Alpha2fBlock, ...]


def detect_kind(path: str | Path) -> str:
    """Return the CLI kind for an EPC result file."""

    table = read_table(path)
    if table.artifact == "sc_tc":
        method = table.metadata.get("method")
        kind = _SC_TC_METHODS.get(method) if isinstance(method, str) else None
        if kind is None:
            raise ArtifactError(
                f"{path}: unsupported sc_tc method {method!r}",
                hint="expected MAD or McMillan",
            )
        return kind
    kind = _ARTIFACT_TO_KIND.get(table.artifact)
    if kind is None:
        raise ArtifactError(f"{path}: unsupported EPC artifact {table.artifact!r}")
    return kind


def read_dataset(path: str | Path) -> Dataset:
    """Read an EPC text/YAML result file as a Dataset."""

    return read_table(path).to_dataset()


def read_table(path: str | Path) -> EpcTable:
    """Read an ARES-EPC text or YAML result."""

    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise ArtifactError(f"EPC result file not found: {source}") from error
    except UnicodeDecodeError as error:
        raise ArtifactError(f"EPC result file {source} is not valid UTF-8") from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(f"cannot read EPC result file {source}: {detail}") from error

    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    try:
        if first == "# ---":
            meta, data_lines = parse_dat_frontmatter(text)
            return _read_dat(source, meta, data_lines)
        document = parse_yaml(text)
        return _read_yaml(source, document)
    except ValueError as error:
        raise ArtifactError(f"{source}: invalid ARES-EPC result: {error}") from error


def read_phonon_spectrum(path: str | Path) -> PhononSpectrumData:
    """Read phonon_spectrum.dat or phonon_spectrum_connected.dat."""

    table = read_table(path)
    if table.artifact not in {"phonon_spectrum", "phonon_spectrum_connected"}:
        raise ArtifactError(f"{path}: expected a phonon spectrum table")
    labels = _require_str_list(table.metadata, "path_labels", path)
    counts = _require_int_list(table.metadata, "path_counts", path)
    nq = _require_int(table.metadata, "nq", path)
    nmodes = _require_int(table.metadata, "nmodes", path)
    if nq < 1 or nmodes < 1:
        raise ArtifactError(f"{path}: nq and nmodes must be positive")
    if len(labels) != len(counts):
        raise ArtifactError(f"{path}: path_labels and path_counts length mismatch")
    names = tuple(column.name for column in table.columns)
    expected = ("distance", "qx_frac", "qy_frac", "qz_frac") + tuple(
        f"mode_{index}" for index in range(nmodes)
    )
    if names[:4] != expected[:4] or len(names) != 4 + nmodes:
        raise ArtifactError(f"{path}: invalid phonon spectrum columns")
    if len(table.rows) != nq:
        raise ArtifactError(f"{path}: frontmatter nq does not match data rows")
    numeric = tuple(_floats(row, path) for row in table.rows)
    distance = tuple(row[0] for row in numeric)
    points = tuple((row[1], row[2], row[3]) for row in numeric)
    frequencies = tuple(row[4:] for row in numeric)
    return PhononSpectrumData(
        labels=tuple(labels),
        counts=tuple(counts),
        distance=distance,
        points=points,
        frequencies=frequencies,
    )


def read_phonon_dos(path: str | Path) -> PhononDosData:
    """Read phonon_dos.dat or phonon_dos_projected.dat."""

    table = read_table(path)
    if table.artifact not in {"phonon_dos", "phonon_dos_projected"}:
        raise ArtifactError(f"{path}: expected a phonon DOS table")
    names = tuple(column.name for column in table.columns)
    if not names or names[0] != "freq_thz" or "total" not in names:
        raise ArtifactError(f"{path}: invalid phonon DOS columns")
    index = {name: position for position, name in enumerate(names)}
    rows = tuple(_floats(row, path) for row in table.rows)
    if not rows:
        raise ArtifactError(f"{path}: phonon DOS has no data rows")
    frequency = tuple(row[index["freq_thz"]] for row in rows)
    total = tuple(row[index["total"]] for row in rows)
    cartesian = tuple(
        (name, tuple(row[index[name]] for row in rows))
        for name in ("dos_x", "dos_y", "dos_z")
        if name in index
    )
    projected = tuple(
        (name, tuple(row[index[name]] for row in rows))
        for name in names
        if name not in {"freq_thz", "total", "dos_x", "dos_y", "dos_z"}
    )
    return PhononDosData(
        frequency_thz=frequency,
        total=total,
        cartesian=cartesian,
        projected=projected,
    )


def read_phonon_thermal(path: str | Path) -> PhononThermalData:
    """Read phonon_thermal.yaml."""

    table = read_table(path)
    if table.artifact != "phonon_thermal":
        raise ArtifactError(f"{path}: expected phonon_thermal.yaml")
    names = tuple(column.name for column in table.columns)
    required = (
        "temperature_k",
        "free_energy_ev",
        "entropy_ev_per_k",
        "heat_capacity_v_ev_per_k",
    )
    if tuple(names[:4]) != required:
        raise ArtifactError(f"{path}: invalid phonon thermal columns")
    rows = tuple(_floats(row, path) for row in table.rows)
    zpe = table.metadata.get("zero_point_energy_ev")
    return PhononThermalData(
        temperatures=tuple(row[0] for row in rows),
        free_energy=tuple(row[1] for row in rows),
        entropy=tuple(row[2] for row in rows),
        heat_capacity=tuple(row[3] for row in rows),
        zero_point_energy_ev=float(zpe) if isinstance(zpe, (int, float)) else None,
    )


def read_alpha2f(path: str | Path) -> Alpha2fData:
    """Read elph_alpha2f.dat."""

    table = read_table(path)
    if table.artifact != "elph_alpha2f":
        raise ArtifactError(f"{path}: expected elph_alpha2f.dat")
    method = table.metadata.get("phonon_self_energy_method")
    if method not in {"double-delta", "finite-frequency"}:
        raise ArtifactError(f"{path}: unsupported phonon self-energy method {method!r}")
    names = tuple(column.name for column in table.columns)
    if method == "double-delta":
        required = ("broadening_ev", "omega_thz", "alpha2f", "lambda_cum")
    else:
        required = (
            "temperature_k",
            "broadening_ev",
            "omega_thz",
            "alpha2f",
            "lambda_cum",
        )
    if names != required:
        raise ArtifactError(f"{path}: invalid alpha2F columns")
    rows = tuple(_floats(row, path) for row in table.rows)
    grouped: dict[tuple[float, float], list[list[float]]] = {}
    for row in rows:
        if method == "double-delta":
            temperature = 0.0
            broadening, omega, alpha2f, lambda_cum = row
        else:
            temperature, broadening, omega, alpha2f, lambda_cum = row
        grouped.setdefault((temperature, broadening), []).append([omega, alpha2f, lambda_cum])
    blocks = tuple(
        Alpha2fBlock(
            temperature_k=temperature,
            broadening_ev=broadening,
            omega_thz=tuple(values[0] for values in rows),
            alpha2f=tuple(values[1] for values in rows),
            lambda_cum=tuple(values[2] for values in rows),
        )
        for (temperature, broadening), rows in sorted(grouped.items())
    )
    return Alpha2fData(method=str(method), blocks=blocks)


def _read_dat(
    source: Path,
    meta: Mapping[str, object],
    data_lines: list[str],
) -> EpcTable:
    artifact = _artifact(meta, source)
    schema = _schema(meta, source)
    names = _require_str_list(meta, "columns", source)
    units = meta.get("units")
    columns = tuple(ColumnSpec(name, _unit_for_column(name, units)) for name in names)
    rows: list[tuple[object, ...]] = []
    for number, line in enumerate(data_lines, start=1):
        parts = line.split()
        if len(parts) != len(columns):
            raise ArtifactError(
                f"{source}: data row {number}: expected {len(columns)} columns, found {len(parts)}"
            )
        rows.append(
            tuple(
                part if column.name in _STRING_COLUMNS else _number(part, source, number)
                for column, part in zip(columns, parts, strict=True)
            )
        )
    if not rows:
        raise ArtifactError(f"{source}: EPC result has no data rows")
    return EpcTable(
        artifact=artifact,
        schema=schema,
        metadata=dict(meta),
        columns=columns,
        rows=tuple(rows),
    )


def _read_yaml(source: Path, document: object) -> EpcTable:
    if not isinstance(document, Mapping):
        raise ArtifactError(f"{source}: expected a YAML mapping")
    artifact = _artifact(document, source)
    schema = _schema(document, source)
    columns, rows = _yaml_rows(document, artifact, source)
    return EpcTable(
        artifact=artifact,
        schema=schema,
        metadata=dict(document),
        columns=columns,
        rows=rows,
    )


def _yaml_rows(
    document: Mapping[str, object],
    artifact: str,
    source: Path,
) -> tuple[tuple[ColumnSpec, ...], tuple[tuple[object, ...], ...]]:
    units = document.get("units")
    if artifact == "phonon_thermal":
        temperatures = _records(document, "temperatures", source)
        fields = (
            "temperature_k",
            "free_energy_ev",
            "entropy_ev_per_k",
            "heat_capacity_v_ev_per_k",
        )
        rows = []
        for index, record in enumerate(temperatures):
            missing = [field for field in fields if field not in record]
            if missing:
                raise ArtifactError(f"{source}: temperatures[{index}] missing {', '.join(missing)}")
            rows.append(tuple(record[field] for field in fields))
        columns = tuple(ColumnSpec(name, _unit_for_column(name, units)) for name in fields)
        return columns, _validate_finite_rows(tuple(rows), source)
    if artifact == "elph_total_lambda":
        fermi = _records(document, "fermi_dos", source)
        entries = _records(document, "entries", source)
        if not fermi or not entries:
            raise ArtifactError(f"{source}: elph_total_lambda requires fermi_dos and entries")
        keys = tuple(
            key
            for key in ("temperature_k", "broadening_ev")
            if key in fermi[0] and key in entries[0]
        )
        if not keys:
            raise ArtifactError(f"{source}: elph_total_lambda lists have no common key")
        merged: dict[tuple[object, ...], dict[str, object]] = {}
        for index, record in enumerate(fermi):
            missing = [k for k in keys if k not in record]
            if missing:
                raise ArtifactError(f"{source}: fermi_dos[{index}] missing {', '.join(missing)}")
            key = tuple(record[k] for k in keys)
            if key in merged:
                raise ArtifactError(f"{source}: duplicate elph_total_lambda key {key}")
            merged[key] = dict(record)
        for index, record in enumerate(entries):
            missing = [k for k in keys if k not in record]
            if missing:
                raise ArtifactError(f"{source}: entries[{index}] missing {', '.join(missing)}")
            key = tuple(record[k] for k in keys)
            if key not in merged:
                raise ArtifactError(f"{source}: unmatched elph_total_lambda key {key}")
            for name, value in record.items():
                if name not in keys and name in merged[key]:
                    raise ArtifactError(f"{source}: duplicate elph_total_lambda field {name}")
                merged[key][name] = value
        names = tuple(
            [
                *keys,
                *[name for name in fermi[0] if name not in keys],
                *[name for name in entries[0] if name not in keys],
            ]
        )
        rows_list: list[tuple[object, ...]] = []
        for record in merged.values():
            missing = [name for name in names if name not in record]
            if missing:
                raise ArtifactError(
                    f"{source}: elph_total_lambda record missing {', '.join(missing)}"
                )
            rows_list.append(tuple(record[name] for name in names))
        rows = _validate_finite_rows(tuple(rows_list), source)
        columns = tuple(ColumnSpec(name, _unit_for_column(name, units)) for name in names)
        return columns, rows
    if "entries" in document:
        records = _records(document, "entries", source)
        return _records_to_table(records, units, source)
    if "temperatures" in document:
        records = _records(document, "temperatures", source)
        return _records_to_table(records, units, source)
    scalars = {
        name: value
        for name, value in document.items()
        if name not in {"format", "artifact", "schema_version", "units"}
        and not isinstance(value, (Mapping, list, tuple))
    }
    if not scalars:
        raise ArtifactError(f"{source}: unsupported EPC result structure for {artifact}")
    return _records_to_table((scalars,), units, source)


def _validate_finite_rows(
    rows: tuple[tuple[object, ...], ...],
    source: Path,
) -> tuple[tuple[object, ...], ...]:
    for row in rows:
        for value in row:
            if isinstance(value, float) and not math.isfinite(value):
                raise ArtifactError(f"{source}: non-finite numeric value {value!r} in EPC result")
    return rows


def _records_to_table(
    records: Sequence[Mapping[str, object]],
    units: object,
    source: Path,
) -> tuple[tuple[ColumnSpec, ...], tuple[tuple[object, ...], ...]]:
    if not records:
        raise ArtifactError(f"{source}: EPC result has no entries")
    names: list[str] = []
    for record in records:
        for name in record:
            if name not in names:
                names.append(name)
    rows = _validate_finite_rows(
        tuple(tuple(record.get(name) for name in names) for record in records),
        source,
    )
    columns = tuple(ColumnSpec(name, _unit_for_column(name, units)) for name in names)
    return columns, rows


def _records(
    document: Mapping[str, object],
    key: str,
    source: Path,
) -> tuple[Mapping[str, object], ...]:
    raw = document.get(key)
    if not isinstance(raw, list) or not raw:
        raise ArtifactError(f"{source}: missing or empty {key!r} sequence")
    if any(not isinstance(record, Mapping) for record in raw):
        raise ArtifactError(f"{source}: {key!r} entries must be mappings")
    return tuple(record for record in raw if isinstance(record, Mapping))


def _artifact(document: Mapping[str, object], source: Path) -> str:
    if document.get("format") != "ares-epc":
        raise ArtifactError(f"{source}: unsupported format {document.get('format')!r}")
    artifact = document.get("artifact")
    if not isinstance(artifact, str) or artifact not in _KNOWN_ARTIFACTS:
        raise ArtifactError(f"{source}: unsupported EPC artifact {artifact!r}")
    return artifact


def _schema(document: Mapping[str, object], source: Path) -> int:
    value = document.get("schema_version")
    if isinstance(value, bool) or not isinstance(value, int) or value != 1:
        raise ArtifactError(f"{source}: unsupported schema_version {value!r}")
    return value


def _require_str_list(
    document: Mapping[str, object],
    key: str,
    source: Path,
) -> list[str]:
    value = document.get(key)
    if not isinstance(value, list) or not value or any(not isinstance(item, str) for item in value):
        raise ArtifactError(f"{source}: {key!r} must be a non-empty string list")
    return value


def _require_int_list(
    document: Mapping[str, object],
    key: str,
    source: Path,
) -> list[int]:
    value = document.get(key)
    if (
        not isinstance(value, list)
        or not value
        or any(isinstance(item, bool) or not isinstance(item, int) for item in value)
    ):
        raise ArtifactError(f"{source}: {key!r} must be a non-empty integer list")
    return value


def _require_int(
    document: Mapping[str, object],
    key: str,
    source: Path,
) -> int:
    value = document.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ArtifactError(f"{source}: {key!r} must be an integer")
    return value


def _unit_for_column(name: str, units: object) -> str | None:
    if isinstance(units, Mapping):
        for key in (name, _UNIT_ALIASES.get(name)):
            if key is not None and key in units and isinstance(units[key], str):
                return str(units[key])
    for suffix, unit in (
        ("_ev", "eV"),
        ("_ha", "Ha"),
        ("_thz", "THz"),
        ("_mev", "meV"),
        ("_k", "K"),
    ):
        if name.endswith(suffix):
            return unit
    return None


def _number(value: str, source: Path, row_number: int) -> float | int:
    try:
        return int(value)
    except ValueError:
        pass
    try:
        parsed = parse_finite_float(value, context=f"{source}: row {row_number}")
    except ArtifactError as error:
        raise ArtifactError(
            f"{source}: row {row_number}: expected a finite number, got {value!r}"
        ) from error
    return parsed


def _floats(row: tuple[object, ...], source: Path) -> tuple[float, ...]:
    values: list[float] = []
    for value in row:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ArtifactError(f"{source}: expected numeric EPC data")
        number = float(value)
        if not math.isfinite(number):
            raise ArtifactError(f"{source}: non-finite EPC data")
        values.append(number)
    return tuple(values)
