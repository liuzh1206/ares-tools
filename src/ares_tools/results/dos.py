"""DOS/PDOS 解析与导出，只做读取、筛选和导出。"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from ares_tools.core.errors import ArtifactError, FileIOError, InputError
from ares_tools.core.schemas import (
    ARES_DOS_SCHEMA,
    ARES_PDOS_SCHEMA,
    DATASET_SCHEMA,
    ColumnSpec,
    Dataset,
)
from ares_tools.results._common import (
    parse_finite_float,
    parse_header_fields,
    parse_int,
)

__all__ = [
    "DosData",
    "DosRow",
    "PdosChannel",
    "PdosData",
    "PdosRow",
    "read_projected",
    "read_total",
    "to_dataset",
    "to_wide_dataset",
]

_DOS_SCALAR_COLUMNS = (
    "energy_ha",
    "energy_ev",
    "dos_states_per_ev",
    "integrated_states",
)
_DOS_SPIN_COLUMNS = _DOS_SCALAR_COLUMNS + (
    "dos_up_states_per_ev",
    "dos_down_states_per_ev",
)
_FERMI_KEYS = (
    "target_fermi_energy_ha",
    "target_fermi_energy_ev",
    "source_fermi_energy_ha",
    "source_fermi_energy_ev",
    "target_fermi_up_ev",
    "target_fermi_down_ev",
)
_ENERGY_COLUMNS = (
    ColumnSpec("energy_ha", "Ha"),
    ColumnSpec("energy_ev", "eV"),
)
_DOS_SCALAR_DATASET_COLUMNS = _ENERGY_COLUMNS + (
    ColumnSpec("dos_states_per_ev", "states/eV"),
    ColumnSpec("integrated_states", "states"),
)
_SPIN_COLUMNS = {
    "up": ColumnSpec("dos_up_states_per_ev", "states/eV"),
    "down": ColumnSpec("dos_down_states_per_ev", "states/eV"),
}


@dataclass(frozen=True)
class DosRow:
    """One row of a total-DOS table."""

    energy_ha: float
    energy_ev: float
    dos_states_per_ev: float
    integrated_states: float
    dos_up_states_per_ev: float | None
    dos_down_states_per_ev: float | None


@dataclass(frozen=True)
class PdosChannel:
    """Metadata for one projected-DOS channel."""

    channel: int
    atom: int
    species: int
    orbital: int
    angular_momentum: int
    m: int | None
    j: float | None
    m_j: float | None
    s_z: float | None
    label: str | None


@dataclass(frozen=True)
class PdosRow:
    """One energy row of a projected-DOS table."""

    energy_ha: float
    energy_ev: float
    total_states_per_ev: float
    channel_values: tuple[float, ...]
    dos_up_states_per_ev: float | None
    dos_down_states_per_ev: float | None


@dataclass(frozen=True)
class DosData:
    """Parsed total DOS data and Fermi metadata."""

    schema: int
    target_fermi_energy_ha: float | None
    target_fermi_energy_ev: float | None
    source_fermi_energy_ha: float | None
    source_fermi_energy_ev: float | None
    target_fermi_up_ev: float | None
    target_fermi_down_ev: float | None
    nspin: int
    rows: tuple[DosRow, ...]


@dataclass(frozen=True)
class PdosData:
    """Parsed projected DOS data, channel metadata, and Fermi metadata."""

    schema: int
    target_fermi_energy_ha: float | None
    target_fermi_energy_ev: float | None
    source_fermi_energy_ha: float | None
    source_fermi_energy_ev: float | None
    target_fermi_up_ev: float | None
    target_fermi_down_ev: float | None
    spilling: float | None
    channel_angles: str | None
    nspin: int
    channels: tuple[PdosChannel, ...]
    rows: tuple[PdosRow, ...]


def read_total(path: str | Path) -> DosData:
    """Read an ARES DOS schema 1 file."""

    return _read(path, kind="dos")


def read_projected(path: str | Path) -> PdosData:
    """Read an ARES PDOS schema 1 file."""

    return _read(path, kind="pdos")


def to_dataset(data: DosData | PdosData, *, spin: str = "all") -> Dataset:
    """Convert DOS/PDOS data to a Dataset with optional spin selection."""

    if spin not in {"all", "up", "down"}:
        raise InputError("spin must be 'all', 'up', or 'down'")
    if isinstance(data, DosData):
        return _dos_to_dataset(data, spin)
    return _pdos_to_dataset(data, spin)


def to_wide_dataset(
    data: DosData | PdosData,
    *,
    spin: str = "all",
    relative_to_fermi: bool = False,
    fermi_energy_ev: float | None = None,
) -> Dataset:
    """Convert DOS/PDOS data to one row per energy with scalar DOS columns."""

    long = to_dataset(data, spin=spin)
    fermi = fermi_energy_ev if fermi_energy_ev is not None else _scalar_fermi_energy_ev(data)
    if relative_to_fermi and fermi is None:
        raise InputError("cannot shift DOS relative to Fermi: no Fermi energy is available")

    source_columns = [column.name for column in long.columns]
    energy_index = source_columns.index("energy_ev")
    if isinstance(data, DosData):
        if spin == "all" and data.nspin == 2:
            selected = (
                ("dos_up", "dos_up_states_per_ev"),
                ("dos_down", "dos_down_states_per_ev"),
            )
        elif spin == "all":
            selected = (("dos", "dos_states_per_ev"),)
        elif spin == "up":
            selected = (("dos", "dos_up_states_per_ev"),)
        else:
            selected = (("dos", "dos_down_states_per_ev"),)
    else:
        selected_list: list[tuple[str, str]] = [
            (name, name) for name in source_columns if name.startswith("channel_")
        ]
        if "dos_up_states_per_ev" in source_columns:
            selected_list.append(("dos_up", "dos_up_states_per_ev"))
        if "dos_down_states_per_ev" in source_columns:
            selected_list.append(("dos_down", "dos_down_states_per_ev"))
        selected = tuple(selected_list)

    columns = (ColumnSpec("energy_ev", "eV"),) + tuple(
        ColumnSpec(name, "states/eV") for name, _source in selected
    )
    indices = [energy_index, *(source_columns.index(source) for _, source in selected)]
    rows = tuple(
        (
            (row[energy_index] - fermi if relative_to_fermi else row[energy_index]),
            *(row[index] for index in indices[1:]),
        )
        for row in long.rows
    )
    metadata = dict(long.metadata)
    metadata.update(
        {
            "layout": "wide",
            "energy_reference": "fermi" if relative_to_fermi else "absolute",
            "energy_unit": "eV",
            "fermi_energy_ev": fermi if relative_to_fermi else None,
        }
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind=long.kind,
        metadata=metadata,
        columns=columns,
        rows=rows,
    )


def _read(path: str | Path, *, kind: str) -> DosData | PdosData:
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8", newline=None) as handle:
            first = handle.readline()
            if kind == "dos":
                if first.startswith("# ARES PDOS"):
                    raise ArtifactError(
                        f"{source}: expected an ARES DOS file, found ARES PDOS",
                        hint="use --kind pdos or read_projected",
                    )
                if not first.startswith("# ARES DOS"):
                    raise ArtifactError(
                        f"unsupported ARES DOS/PDOS file: {source}",
                        hint="expected a header starting with '# ARES DOS' or '# ARES PDOS'",
                    )
                return _parse_total(first, handle, source)
            if first.startswith("# ARES DOS"):
                raise ArtifactError(
                    f"{source}: expected an ARES PDOS file, found ARES DOS",
                    hint="use --kind total or read_total",
                )
            if not first.startswith("# ARES PDOS"):
                raise ArtifactError(
                    f"unsupported ARES DOS/PDOS file: {source}",
                    hint="expected a header starting with '# ARES DOS' or '# ARES PDOS'",
                )
            return _parse_projected(first, handle, source)
    except FileNotFoundError as error:
        raise ArtifactError(
            f"DOS/PDOS data file not found: {source}",
            hint="check --file or the report artifact list",
        ) from error
    except UnicodeDecodeError as error:
        raise ArtifactError(
            f"DOS/PDOS data file {source} is not valid UTF-8",
            hint="check that the file was written by ARES",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read DOS/PDOS data file {source}: {detail}",
            hint="check that the file is readable",
        ) from error


def _parse_total(first: str, lines: Iterator[str], path: Path) -> DosData:
    _parse_first_header(first, path, kind="DOS", expected_schema=ARES_DOS_SCHEMA)
    fermi = _empty_fermi()
    columns: tuple[str, ...] | None = None
    rows: list[DosRow] = []

    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if columns is None:
            if not stripped:
                continue
            if not stripped.startswith("#"):
                raise _file_error(path, line_number, "data row before the column header")
            header = tuple(stripped[1:].split())
            if header in (_DOS_SCALAR_COLUMNS, _DOS_SPIN_COLUMNS):
                columns = header
                continue
            if header and header[0] == "energy_ha":
                raise _file_error(path, line_number, "unexpected DOS column header")
            _parse_fermi_fields(
                parse_header_fields(stripped),
                fermi,
                path=path,
                line_number=line_number,
            )
            continue

        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) != len(columns):
            raise _file_error(
                path,
                line_number,
                f"expected {len(columns)} columns, got {len(parts)}",
            )
        rows.append(
            DosRow(
                energy_ha=parse_finite_float(
                    parts[0],
                    context=f"{path}:{line_number}: energy_ha",
                ),
                energy_ev=parse_finite_float(
                    parts[1],
                    context=f"{path}:{line_number}: energy_ev",
                ),
                dos_states_per_ev=parse_finite_float(
                    parts[2],
                    context=f"{path}:{line_number}: dos_states_per_ev",
                ),
                integrated_states=parse_finite_float(
                    parts[3],
                    context=f"{path}:{line_number}: integrated_states",
                ),
                dos_up_states_per_ev=(
                    parse_finite_float(
                        parts[4],
                        context=f"{path}:{line_number}: dos_up_states_per_ev",
                    )
                    if len(columns) == 6
                    else None
                ),
                dos_down_states_per_ev=(
                    parse_finite_float(
                        parts[5],
                        context=f"{path}:{line_number}: dos_down_states_per_ev",
                    )
                    if len(columns) == 6
                    else None
                ),
            )
        )

    if columns is None:
        raise ArtifactError(f"{path}: missing DOS column header")
    if not rows:
        raise ArtifactError(f"{path}: DOS file has no data rows")
    nspin = 2 if len(columns) == 6 else 1
    return DosData(
        schema=ARES_DOS_SCHEMA,
        nspin=nspin,
        rows=tuple(rows),
        **fermi,
    )


def _parse_projected(first: str, lines: Iterator[str], path: Path) -> PdosData:
    _parse_first_header(first, path, kind="PDOS", expected_schema=ARES_PDOS_SCHEMA)
    fermi = _empty_fermi()
    channels: list[PdosChannel] = []
    spilling: float | None = None
    channel_angles: str | None = None
    columns: tuple[str, ...] | None = None
    nspin: int | None = None
    rows: list[PdosRow] = []

    for line_number, line in enumerate(lines, start=2):
        stripped = line.strip()
        if columns is None:
            if not stripped:
                continue
            if not stripped.startswith("#"):
                raise _file_error(path, line_number, "data row before the column header")
            header = tuple(stripped[1:].split())
            if header and header[0] == "energy_ha":
                if not channels:
                    raise _file_error(path, line_number, "PDOS file declares no channels")
                channel_columns = tuple(f"channel_{channel.channel}" for channel in channels)
                expected_scalar = (
                    "energy_ha",
                    "energy_ev",
                    "total_states_per_ev",
                ) + channel_columns
                expected_spin = expected_scalar + (
                    "dos_up_states_per_ev",
                    "dos_down_states_per_ev",
                )
                if header == expected_scalar:
                    columns = header
                    nspin = 1
                    continue
                if header == expected_spin:
                    columns = header
                    nspin = 2
                    continue
                raise _file_error(path, line_number, "unexpected PDOS column header")
            if stripped.startswith("# channel="):
                channels.append(
                    _parse_channel_line(
                        stripped,
                        path=path,
                        line_number=line_number,
                        expected_channel=len(channels) + 1,
                    )
                )
                continue
            if stripped.startswith("# spilling="):
                spilling = parse_finite_float(
                    stripped.split("=", 1)[1].strip(),
                    context=f"{path}:{line_number}: spilling",
                )
                continue
            if stripped.startswith("# channel_angles="):
                channel_angles = stripped.split("=", 1)[1].strip()
                continue
            _parse_fermi_fields(
                parse_header_fields(stripped),
                fermi,
                path=path,
                line_number=line_number,
            )
            continue

        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if len(parts) != len(columns):
            raise _file_error(
                path,
                line_number,
                f"expected {len(columns)} columns, got {len(parts)}",
            )
        channel_count = len(channels)
        rows.append(
            PdosRow(
                energy_ha=parse_finite_float(
                    parts[0],
                    context=f"{path}:{line_number}: energy_ha",
                ),
                energy_ev=parse_finite_float(
                    parts[1],
                    context=f"{path}:{line_number}: energy_ev",
                ),
                total_states_per_ev=parse_finite_float(
                    parts[2],
                    context=f"{path}:{line_number}: total_states_per_ev",
                ),
                channel_values=tuple(
                    parse_finite_float(
                        parts[3 + index],
                        context=f"{path}:{line_number}: channel_{index + 1}",
                    )
                    for index in range(channel_count)
                ),
                dos_up_states_per_ev=(
                    parse_finite_float(
                        parts[3 + channel_count],
                        context=f"{path}:{line_number}: dos_up_states_per_ev",
                    )
                    if nspin == 2
                    else None
                ),
                dos_down_states_per_ev=(
                    parse_finite_float(
                        parts[4 + channel_count],
                        context=f"{path}:{line_number}: dos_down_states_per_ev",
                    )
                    if nspin == 2
                    else None
                ),
            )
        )

    if columns is None or nspin is None:
        raise ArtifactError(f"{path}: missing PDOS column header")
    if not channels:
        raise ArtifactError(f"{path}: PDOS file declares no channels")
    if not rows:
        raise ArtifactError(f"{path}: PDOS file has no data rows")
    return PdosData(
        schema=ARES_PDOS_SCHEMA,
        spilling=spilling,
        channel_angles=channel_angles,
        nspin=nspin,
        channels=tuple(channels),
        rows=tuple(rows),
        **fermi,
    )


def _parse_first_header(
    first: str,
    path: Path,
    *,
    kind: str,
    expected_schema: int,
) -> None:
    line = first.strip()
    marker = f"# ARES {kind}"
    if not line.startswith(marker + " "):
        raise _file_error(path, 1, f"expected header starting with {marker!r}")
    fields = parse_header_fields(line)
    if "schema" not in fields:
        raise _file_error(path, 1, "missing schema in header")
    schema = parse_int(fields["schema"], context=f"{path}:1: schema")
    if schema != expected_schema:
        raise ArtifactError(
            f"{path}: unsupported ARES {kind} schema {schema}; supported: {expected_schema}"
        )
    if fields.get("energy_units") != "Ha,eV":
        raise _file_error(path, 1, "unsupported or missing energy_units; expected 'Ha,eV'")
    if fields.get("dos_unit") != "states/eV":
        raise _file_error(path, 1, "unsupported or missing dos_unit; expected 'states/eV'")


def _parse_channel_line(
    line: str,
    *,
    path: Path,
    line_number: int,
    expected_channel: int,
) -> PdosChannel:
    fields = parse_header_fields(line)
    for key in ("channel", "atom", "species", "orbital", "l"):
        if key not in fields:
            raise _file_error(path, line_number, f"channel line is missing {key}")
    channel = _positive_int(
        fields["channel"],
        path,
        line_number,
        "channel",
        allow_zero=False,
    )
    if channel != expected_channel:
        raise _file_error(
            path,
            line_number,
            f"expected channel {expected_channel}, got {channel}",
        )
    atom = _positive_int(fields["atom"], path, line_number, "atom", allow_zero=False)
    species = _positive_int(
        fields["species"],
        path,
        line_number,
        "species",
        allow_zero=False,
    )
    orbital = _positive_int(
        fields["orbital"],
        path,
        line_number,
        "orbital",
        allow_zero=False,
    )
    angular_momentum = _positive_int(
        fields["l"],
        path,
        line_number,
        "l",
        allow_zero=True,
    )
    m = parse_int(fields["m"], context=f"{path}:{line_number}: m") if "m" in fields else None
    j = (
        parse_finite_float(fields["j"], context=f"{path}:{line_number}: j")
        if "j" in fields
        else None
    )
    m_j = (
        parse_finite_float(fields["m_j"], context=f"{path}:{line_number}: m_j")
        if "m_j" in fields
        else None
    )
    s_z = (
        parse_finite_float(fields["s_z"], context=f"{path}:{line_number}: s_z")
        if "s_z" in fields
        else None
    )
    label = _channel_label(fields.get("label"))
    return PdosChannel(
        channel=channel,
        atom=atom,
        species=species,
        orbital=orbital,
        angular_momentum=angular_momentum,
        m=m,
        j=j,
        m_j=m_j,
        s_z=s_z,
        label=label,
    )


def _channel_label(value: str | None) -> str | None:
    if value is None:
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        value = value[1:-1]
    return value or None


def _parse_fermi_fields(
    fields: dict[str, str],
    fermi: dict[str, float | None],
    *,
    path: Path,
    line_number: int,
) -> None:
    for key in _FERMI_KEYS:
        if key in fields:
            fermi[key] = parse_finite_float(
                fields[key],
                context=f"{path}:{line_number}: {key}",
            )


def _empty_fermi() -> dict[str, float | None]:
    return {key: None for key in _FERMI_KEYS}


def _positive_int(
    value: str,
    path: Path,
    line_number: int,
    field: str,
    *,
    allow_zero: bool,
) -> int:
    parsed = parse_int(value, context=f"{path}:{line_number}: {field}")
    minimum = 0 if allow_zero else 1
    if parsed < minimum:
        raise _file_error(
            path,
            line_number,
            f"{field} must be at least {minimum}",
        )
    return parsed


def _dos_to_dataset(data: DosData, spin: str) -> Dataset:
    if data.nspin == 1 and spin != "all":
        raise InputError("DOS data is not spin-polarized; use --spin all")
    if spin == "all":
        selected_spins = [1] if data.nspin == 1 else [1, 2]
        columns = _DOS_SCALAR_DATASET_COLUMNS
        rows: tuple[tuple[object, ...], ...] = tuple(
            (
                row.energy_ha,
                row.energy_ev,
                row.dos_states_per_ev,
                row.integrated_states,
                *(
                    (
                        row.dos_up_states_per_ev,
                        row.dos_down_states_per_ev,
                    )
                    if data.nspin == 2
                    else ()
                ),
            )
            for row in data.rows
        )
        if data.nspin == 2:
            columns = columns + (
                _SPIN_COLUMNS["up"],
                _SPIN_COLUMNS["down"],
            )
    else:
        selected_spins = [1] if spin == "up" else [2]
        selected_column = _SPIN_COLUMNS[spin]
        columns = _ENERGY_COLUMNS + (selected_column,)
        rows = tuple(
            (
                row.energy_ha,
                row.energy_ev,
                row.dos_up_states_per_ev if spin == "up" else row.dos_down_states_per_ev,
            )
            for row in data.rows
        )
    metadata = _common_metadata(
        data,
        source_format="dos",
        spin_channels=selected_spins,
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind="dos",
        metadata=metadata,
        columns=columns,
        rows=rows,
    )


def _pdos_to_dataset(data: PdosData, spin: str) -> Dataset:
    if data.nspin == 1 and spin != "all":
        raise InputError("PDOS data is not spin-polarized; use --spin all")
    if spin == "all":
        selected_channels = data.channels
        selected_spins = [1] if data.nspin == 1 else [1, 2]
        columns = _pdos_columns(selected_channels)
        if data.nspin == 2:
            columns = columns + (
                _SPIN_COLUMNS["up"],
                _SPIN_COLUMNS["down"],
            )
        rows = tuple(
            (
                row.energy_ha,
                row.energy_ev,
                row.total_states_per_ev,
                *row.channel_values,
                *(
                    (
                        row.dos_up_states_per_ev,
                        row.dos_down_states_per_ev,
                    )
                    if data.nspin == 2
                    else ()
                ),
            )
            for row in data.rows
        )
    else:
        if any(channel.s_z is None for channel in data.channels):
            raise InputError("PDOS channels are not all spin-resolved; use --spin all")
        positive = spin == "up"
        positions = tuple(
            index
            for index, channel in enumerate(data.channels)
            if channel.s_z is not None
            and ((channel.s_z > 0.0) if positive else (channel.s_z < 0.0))
        )
        if not positions:
            raise InputError(f"no PDOS channels match spin {spin}")
        selected_channels = tuple(data.channels[index] for index in positions)
        selected_spins = [1] if spin == "up" else [2]
        columns = _energy_columns_for_channels(selected_channels)
        columns = columns + (_SPIN_COLUMNS[spin],)
        rows = tuple(
            (
                row.energy_ha,
                row.energy_ev,
                *(row.channel_values[index] for index in positions),
                row.dos_up_states_per_ev if spin == "up" else row.dos_down_states_per_ev,
            )
            for row in data.rows
        )
    metadata = _common_metadata(
        data,
        source_format="pdos",
        spin_channels=selected_spins,
    )
    metadata.update(
        {
            "spilling": data.spilling,
            "channel_angles": data.channel_angles,
            "channels": [
                {
                    "channel": channel.channel,
                    "atom": channel.atom,
                    "species": channel.species,
                    "orbital": channel.orbital,
                    "l": channel.angular_momentum,
                    "m": channel.m,
                    "j": channel.j,
                    "m_j": channel.m_j,
                    "s_z": channel.s_z,
                    "label": channel.label,
                }
                for channel in selected_channels
            ],
        }
    )
    return Dataset(
        schema=DATASET_SCHEMA,
        kind="pdos",
        metadata=metadata,
        columns=columns,
        rows=rows,
    )


def _pdos_columns(
    channels: tuple[PdosChannel, ...],
) -> tuple[ColumnSpec, ...]:
    return (
        _ENERGY_COLUMNS
        + (ColumnSpec("total_states_per_ev", "states/eV"),)
        + tuple(ColumnSpec(f"channel_{channel.channel}", "states/eV") for channel in channels)
    )


def _scalar_fermi_energy_ev(data: DosData | PdosData) -> float | None:
    if data.target_fermi_energy_ev is not None:
        return data.target_fermi_energy_ev
    return data.source_fermi_energy_ev


def _energy_columns_for_channels(
    channels: tuple[PdosChannel, ...],
) -> tuple[ColumnSpec, ...]:
    return _ENERGY_COLUMNS + tuple(
        ColumnSpec(f"channel_{channel.channel}", "states/eV") for channel in channels
    )


def _common_metadata(
    data: DosData | PdosData,
    *,
    source_format: str,
    spin_channels: list[int],
) -> dict[str, object]:
    return {
        "source_format": source_format,
        "source_schema": data.schema,
        "energy_units": ["Ha", "eV"],
        "dos_unit": "states/eV",
        "spin_channels": spin_channels,
        "nspin": data.nspin,
        "spin_polarized": data.nspin > 1,
        "target_fermi_energy_ha": data.target_fermi_energy_ha,
        "target_fermi_energy_ev": data.target_fermi_energy_ev,
        "source_fermi_energy_ha": data.source_fermi_energy_ha,
        "source_fermi_energy_ev": data.source_fermi_energy_ev,
        "target_fermi_up_ev": data.target_fermi_up_ev,
        "target_fermi_down_ev": data.target_fermi_down_ev,
    }


def _file_error(path: Path, line_number: int, message: str) -> ArtifactError:
    return ArtifactError(f"{path}:{line_number}: {message}")
