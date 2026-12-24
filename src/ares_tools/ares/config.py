"""读取、生成、派生、应用 TOML 配置。

负责结构化的读写、任务派生和格式检查，不负责判断 ARES 的全部物理约束。
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import toml

from ares_tools.ares import vocabulary
from ares_tools.ares.structures import Structure, read_structure
from ares_tools.core.errors import FileIOError, InputError, UsageError
from ares_tools.core.fs import write_text

__all__ = [
    "INIT_DFTU_FORMULATIONS",
    "INIT_DFTU_PROJECTORS",
    "INIT_NSPIN",
    "INIT_TASKS",
    "INIT_VDW_RECIPES",
    "INIT_XC_BACKENDS",
    "build_init_config",
    "load",
    "write_init_config",
]

INIT_TASKS = ("scf", "relax", "vc-relax", "md")
INIT_NSPIN = (1, 2, 4)
INIT_XC_BACKENDS = tuple(word for _code, word in vocabulary.ENUM_TABLES["system.xc_backend"])
INIT_DFTU_FORMULATIONS = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["advanced.dftu.formulation"]
)
INIT_DFTU_PROJECTORS = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["advanced.dftu.projector"][:2]
)
INIT_VDW_RECIPES = vocabulary.VDW_D3_RECIPE_NAMES


class _AresTomlDecoder(toml.TomlDecoder):
    """TOML decoder that accepts ARES mixed-type arrays such as k-point paths."""

    def __init__(self) -> None:
        super().__init__()

    def load_array(self, a: str) -> list[object]:
        body = a[1:-1].strip()
        if not body:
            return []

        items: list[str] = []
        start = 0
        depth = 0
        quote: str | None = None
        escaped = False
        for index, char in enumerate(body):
            if quote is not None:
                if quote == '"' and escaped:
                    escaped = False
                elif quote == '"' and char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                continue
            if char in ('"', "'"):
                quote = char
                continue
            if char in "[{":
                depth += 1
                continue
            if char in "]}":
                depth -= 1
                if depth < 0:
                    raise ValueError("unbalanced closing bracket in array")
                continue
            if char == "," and depth == 0:
                items.append(body[start:index])
                start = index + 1
        if quote is not None:
            raise ValueError("unterminated string in array")
        if depth != 0:
            raise ValueError("unbalanced bracket in array")
        items.append(body[start:])

        values: list[object] = []
        for index, item in enumerate(items):
            stripped = item.strip()
            if not stripped:
                if index == len(items) - 1:
                    continue
                raise ValueError("empty array element")
            value, _kind = self.load_value(stripped)
            values.append(value)
        return values


def load(path: str | Path) -> dict[str, Any]:
    """Read an ARES input TOML file and return the normalized vocabulary model.

    Parameters
    ----------
    path:
        Input TOML file to read.

    Returns
    -------
    dict[str, Any]
        Document using canonical lowercase names and enum words internally.

    Raises
    ------
    FileIOError
        The file cannot be read.
    InputError
        The file is not valid UTF-8 or TOML, or violates the ARES vocabulary.
    """

    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError(
            f"configuration file {source} is not valid UTF-8",
            hint="save the configuration file as UTF-8",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read configuration file {source}: {detail}",
            hint="check that the path exists and is readable",
        ) from error

    try:
        document = toml.loads(text)
    except toml.TomlDecodeError as error:
        if "Not a homogeneous array" not in str(error):
            raise _invalid_toml(source, error) from error
        try:
            document = toml.loads(text, decoder=_AresTomlDecoder())
        except toml.TomlDecodeError as relaxed_error:
            raise _invalid_toml(source, relaxed_error) from relaxed_error

    try:
        return vocabulary.normalize_document(document)
    except InputError as error:
        raise InputError(
            f"configuration file {source}: {error.message}",
            hint=error.hint,
        ) from error


def build_init_config(
    *,
    task: str,
    structure_path: str | Path,
    species: Sequence[str],
    pseudo_dir: str | Path,
    output_path: str | Path,
    nspin: int | None = None,
    lspinorb: bool = False,
    starting_magnetization: Sequence[str] = (),
    spin_angle: Sequence[str] = (),
    input_dft: str | None = None,
    xc_backend: str | None = None,
    vdw_correction: str = "none",
    hubbard: Sequence[str] = (),
    hubbard_atom: Sequence[str] = (),
    dftu_formulation: str | None = None,
    dftu_projector: str | None = None,
    v_pairs: str | Path | None = None,
    prefix: str | None = None,
    outdir: str = "out",
    ecut: float | None = None,
    erho: float | None = None,
    fft_grid: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Build an emitted ARES TOML document for a self-contained task."""

    if task not in INIT_TASKS:
        raise InputError(
            f"unsupported config-init task {task!r}",
            hint="supported tasks: " + ", ".join(INIT_TASKS),
        )
    if nspin is not None and (
        isinstance(nspin, bool) or not isinstance(nspin, int) or nspin not in INIT_NSPIN
    ):
        raise InputError(
            f"unsupported NSPIN value {nspin!r}",
            hint="NSPIN must be 1, 2, or 4",
        )
    if lspinorb and nspin != 4:
        raise InputError(
            "--lspinorb requires --nspin 4",
            hint="set --nspin 4 for noncollinear spin-orbit calculations",
        )
    if not isinstance(pseudo_dir, (str, Path)) or str(pseudo_dir) == "":
        raise InputError("pseudo directory must not be empty")
    if not isinstance(outdir, str) or not outdir:
        raise InputError("outdir must not be empty")

    structure = read_structure(structure_path)
    config_dir = Path(output_path).resolve().parent
    structure_value = _relative_path(Path(structure_path).resolve(), config_dir)
    pseudo_value = _relative_path(Path(pseudo_dir).resolve(), config_dir)
    species_mapping = _parse_species(species, structure)
    magnetizations = _parse_magnetization(starting_magnetization, structure)
    angles = _parse_spin_angles(spin_angle, structure)
    if magnetizations and nspin not in (2, 4):
        raise InputError(
            "--starting-magnetization requires --nspin 2 or 4",
            hint="set --nspin 2 or 4 for magnetic species",
        )
    if angles and nspin != 4:
        raise InputError(
            "--spin-angle requires --nspin 4",
            hint="sets the initial magnetization direction for noncollinear spins",
        )
    prefix_value = prefix if prefix is not None else _default_prefix(structure)
    if not isinstance(prefix_value, str) or not prefix_value:
        raise InputError(
            "prefix must not be empty; pass --prefix for a zero-atom species list",
            hint="use --prefix PREFIX",
        )

    xc = _xc_system(input_dft, xc_backend)
    uses_hybrid = xc.get("input_dft") in vocabulary.INPUT_DFT_HYBRID
    if vdw_correction not in INIT_VDW_RECIPES:
        raise InputError(
            f"unsupported vdW correction {vdw_correction!r}",
            hint="supported recipes: " + ", ".join(INIT_VDW_RECIPES),
        )
    vdw_code = vocabulary.vdw_recipe_code(vdw_correction)

    system: dict[str, Any] = {}
    if nspin is not None:
        system["nspin"] = nspin
    if lspinorb:
        system["lspinorb"] = True
    system.update(xc)
    system["vdw_correction"] = vdw_code
    if ecut is not None:
        system["ecutwfc"] = _nonnegative_finite(ecut, "--ecut")
    if erho is not None:
        system["ecutrho"] = _nonnegative_finite(erho, "--erho")
    if fft_grid is not None:
        grid = _fft_grid(fft_grid)
        system["nr1"] = grid[0]
        system["nr2"] = grid[1]
        system["nr3"] = grid[2]

    species_entries: list[dict[str, Any]] = []
    for label in structure.species_labels:
        entry: dict[str, Any] = {
            "label": label,
            "pseudo": species_mapping[label],
        }
        if label in magnetizations:
            entry["starting_magnetization"] = magnetizations[label]
        if label in angles:
            entry["angle1_deg"], entry["angle2_deg"] = angles[label]
        species_entries.append(entry)

    advanced = _advanced_section(
        structure=structure,
        hubbard=hubbard,
        hubbard_atom=hubbard_atom,
        dftu_formulation=dftu_formulation,
        dftu_projector=dftu_projector,
        v_pairs=v_pairs,
        config_dir=config_dir,
    )
    document: dict[str, Any] = {
        "control": {
            "calculation": task,
            "structure": structure_value,
            "pseudo_dir": pseudo_value,
            "prefix": prefix_value,
            "outdir": outdir,
        },
        "species": species_entries,
        "system": system,
    }
    if advanced is not None:
        document["advanced"] = advanced
    if uses_hybrid:
        document["symmetry"] = {"use_symmetry": False}
    document["kpoints"] = {"mode": "gamma"}
    document["output"] = {}
    return vocabulary.emit_document(document)


def write_init_config(
    *,
    output_path: str | Path,
    force: bool = False,
    **options: Any,
) -> Path:
    """Write an initial ARES configuration atomically, refusing overwrite by default."""

    if str(output_path) == "-":
        raise UsageError(
            "configuration output must be a file path",
            hint="use -o FILE; config init does not write to stdout",
        )
    output = Path(output_path).resolve()
    structure_option = options.get("structure_path")
    if structure_option is not None and output == Path(structure_option).resolve():
        raise FileIOError(
            "refusing to overwrite the source structure file",
            hint="choose a different --output path",
        )
    v_pairs_option = options.get("v_pairs")
    if v_pairs_option is not None and output == Path(v_pairs_option).resolve():
        raise FileIOError(
            "refusing to overwrite the VPAIRS input file",
            hint="choose a different --output path",
        )
    document = build_init_config(output_path=output, **options)
    write_text(output, _render_init_toml(document), force=force)
    return output


def _render_init_toml(document: Mapping[str, Any]) -> str:
    sections: list[str] = []
    for name in ("CTRL", "SPEC", "SYS", "ADV", "SYMMET", "KPTS", "OUT"):
        if name in document:
            sections.append(toml.dumps({name: document[name]}).strip())
    return "\n\n".join(sections) + "\n"


def _relative_path(target: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(target, base)).as_posix()
    except ValueError:
        return target.as_posix()


def _parse_species(items: Sequence[str], structure: Structure) -> dict[str, str]:
    mapping: dict[str, str] = {}
    labels = set(structure.species_labels)
    for item in items:
        if not isinstance(item, str):
            raise InputError("--species entries must be strings")
        label, separator, pseudo = item.partition(":")
        label = label.strip()
        pseudo = pseudo.strip()
        if not separator or not label or not pseudo:
            raise InputError(f"invalid --species value {item!r}; expected LABEL:PSEUDO")
        if label in mapping:
            raise InputError(f"duplicate --species label {label!r}")
        if label not in labels:
            raise InputError(f"species label {label!r} is not present in the structure")
        mapping[label] = pseudo
    missing = [label for label in structure.species_labels if label not in mapping]
    if missing:
        raise InputError(
            "missing --species mapping for " + ", ".join(repr(label) for label in missing),
            hint="provide one --species LABEL:PSEUDO for every structure species",
        )
    return mapping


def _default_prefix(structure: Structure) -> str:
    counts = [0] * len(structure.species_labels)
    for index in structure.species_indices:
        counts[index] += 1
    return "".join(
        f"{label}{count}" for label, count in zip(structure.species_labels, counts) if count > 0
    )


def _parse_magnetization(
    items: Sequence[str],
    structure: Structure,
) -> dict[str, float]:
    values: dict[str, float] = {}
    labels = set(structure.species_labels)
    for item in items:
        label, separator, raw = item.partition(":")
        label = label.strip()
        raw = raw.strip()
        if not separator or not label or not raw:
            raise InputError(
                f"invalid --starting-magnetization value {item!r}; expected LABEL:VALUE"
            )
        if label not in labels:
            raise InputError(f"unknown magnetization species label {label!r}")
        if label in values:
            raise InputError(f"duplicate --starting-magnetization for {label!r}")
        values[label] = _finite_float(raw, "--starting-magnetization")
    return values


def _parse_spin_angles(
    items: Sequence[str],
    structure: Structure,
) -> dict[str, tuple[float, float]]:
    values: dict[str, tuple[float, float]] = {}
    labels = set(structure.species_labels)
    for item in items:
        parts = item.split(":")
        if len(parts) != 3:
            raise InputError(f"invalid --spin-angle value {item!r}; expected LABEL:ANGLE1:ANGLE2")
        label = parts[0].strip()
        if not label or not parts[1].strip() or not parts[2].strip():
            raise InputError(f"invalid --spin-angle value {item!r}; expected LABEL:ANGLE1:ANGLE2")
        if label not in labels:
            raise InputError(f"unknown spin-angle species label {label!r}")
        if label in values:
            raise InputError(f"duplicate --spin-angle for {label!r}")
        values[label] = (
            _finite_float(parts[1], "--spin-angle"),
            _finite_float(parts[2], "--spin-angle"),
        )
    return values


def _xc_system(
    input_dft: str | None,
    xc_backend: str | None,
) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    if input_dft is not None:
        fields["input_dft"] = _parse_input_dft(input_dft)
    if xc_backend is not None:
        if xc_backend not in INIT_XC_BACKENDS:
            raise InputError(
                f"unsupported XC backend {xc_backend!r}",
                hint="use --xc-backend builtin or --xc-backend libxc",
            )
        fields["xc_backend"] = vocabulary.enum_code("system.xc_backend", xc_backend)
    if not fields:
        return {}
    normalized = vocabulary.normalize_document({"system": fields})["system"]
    if (
        normalized.get("input_dft") in vocabulary.INPUT_DFT_LIBXC_ONLY
        and normalized.get("xc_backend") != "libxc"
    ):
        raise InputError(
            "scan/r2scan requires --xc-backend libxc",
            hint="use --xc-backend libxc for meta-GGA functionals",
        )
    return normalized


def _parse_input_dft(raw: str) -> str | int | list[int]:
    value = raw.strip()
    if not value:
        raise InputError("--input-dft must not be empty")
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    stripped = value.strip("[]")
    parts = [part.strip() for part in stripped.split(",")]
    if len(parts) == 2 and all(re.fullmatch(r"[+-]?\d+", part) for part in parts):
        return [int(parts[0]), int(parts[1])]
    if "," in value or value.startswith("[") or value.endswith("]"):
        raise InputError(
            f"invalid --input-dft pair {raw!r}",
            hint="use a functional name, integer code, or exchange,correlation pair",
        )
    return value


def _advanced_section(
    *,
    structure: Structure,
    hubbard: Sequence[str],
    hubbard_atom: Sequence[str],
    dftu_formulation: str | None,
    dftu_projector: str | None,
    v_pairs: str | Path | None,
    config_dir: Path,
) -> dict[str, Any] | None:
    entries = _parse_hubbard(hubbard, structure, atom_targets=False)
    entries.extend(_parse_hubbard(hubbard_atom, structure, atom_targets=True))
    if not entries:
        if dftu_formulation is not None or dftu_projector is not None or v_pairs is not None:
            raise InputError("DFT+U/V options require --hubbard or --hubbard-atom")
        return None
    dftu: dict[str, Any] = {"enable": True}
    if dftu_formulation is not None:
        if dftu_formulation not in INIT_DFTU_FORMULATIONS:
            raise InputError(
                f"unsupported DFTU formulation {dftu_formulation!r}",
                hint="use dudarev or liechtenstein",
            )
        dftu["formulation"] = dftu_formulation
    if dftu_projector is not None:
        if dftu_projector not in INIT_DFTU_PROJECTORS:
            raise InputError(
                f"unsupported DFTU projector {dftu_projector!r}",
                hint="use atomic or ortho-atomic",
            )
        dftu["projector"] = dftu_projector
    if v_pairs is not None:
        v_path = Path(v_pairs)
        _ensure_readable_file(v_path, "--v-pairs")
        dftu["v_pairs"] = _relative_path(v_path.resolve(), config_dir)
    dftu["hubbard"] = entries
    return {"dftu": dftu}


def _parse_hubbard(
    items: Sequence[str],
    structure: Structure,
    *,
    atom_targets: bool,
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    labels = set(structure.species_labels)
    option = "--hubbard-atom" if atom_targets else "--hubbard"
    for item in items:
        parts = item.split(":")
        if len(parts) not in (3, 4):
            raise InputError(f"invalid {option} value {item!r}; expected TARGET:ORBITAL:U[:J]")
        target = parts[0].strip()
        orbital = parts[1].strip()
        if not target or not orbital:
            raise InputError(f"invalid {option} value {item!r}; expected TARGET:ORBITAL:U[:J]")
        u = _nonnegative_float(parts[2], f"{option} U")
        j = _nonnegative_float(parts[3], f"{option} J") if len(parts) == 4 else 0.0
        if j > u:
            raise InputError(
                f"{option} J must not be greater than U",
                hint="use J <= U in Hartree",
            )
        entry: dict[str, Any] = {}
        if atom_targets:
            try:
                atom = int(target)
            except ValueError as error:
                raise InputError(
                    f"invalid {option} atom {target!r}; expected a 1-based integer"
                ) from error
            if atom < 1 or atom > structure.natoms:
                raise InputError(f"{option} atom {atom} is outside 1..{structure.natoms}")
            entry["atoms"] = [atom]
        else:
            if target not in labels:
                raise InputError(f"unknown Hubbard species label {target!r}")
            entry["species"] = target
        entry["orbital"] = orbital
        entry["u"] = u
        entry["j"] = j
        entries.append(entry)
    return entries


def _finite_float(value: str, option: str) -> float:
    try:
        result = float(value)
    except ValueError as error:
        raise InputError(f"invalid {option} value {value!r}") from error
    if not math.isfinite(result):
        raise InputError(f"{option} value must be finite")
    return result


def _nonnegative_finite(value: float, option: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{option} value must be a finite non-negative number")
    result = float(value)
    if not math.isfinite(result) or result < 0.0:
        raise InputError(f"{option} value must be a finite non-negative number")
    return result


def _nonnegative_float(value: str, option: str) -> float:
    return _nonnegative_finite(_finite_float(value, option), option)


def _fft_grid(values: Sequence[int]) -> tuple[int, int, int]:
    grid = list(values)
    if len(grid) != 3:
        raise InputError("FFT grid must contain exactly three positive integers")
    for value in grid:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise InputError("FFT grid must contain exactly three positive integers")
    return (grid[0], grid[1], grid[2])


def _ensure_readable_file(path: Path, option: str) -> None:
    try:
        if not path.is_file():
            raise FileIOError(f"{option} file does not exist: {path}")
        with path.open("rb"):
            pass
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read {option} file {path}: {detail}",
            hint="check that the file exists and is readable",
        ) from error


def _invalid_toml(source: Path, error: toml.TomlDecodeError) -> InputError:
    return InputError(
        f"invalid TOML in configuration file {source}: {error}",
        hint="check the TOML syntax around the reported position",
    )
