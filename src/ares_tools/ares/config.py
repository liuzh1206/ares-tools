"""读取、生成、派生、应用 TOML 配置。

负责结构化的读写、任务派生和格式检查，不负责判断 ARES 的全部物理约束。
"""

from __future__ import annotations

import copy
import math
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from difflib import unified_diff
from pathlib import Path
from types import MappingProxyType
from typing import Any

import toml

from ares_tools.ares import pao as pao_rules
from ares_tools.ares import vocabulary
from ares_tools.ares.input_comments import FIELD_COMMENT_COLUMN, PAO_FIELD_COMMENTS
from ares_tools.ares.structures import Structure, read_structure
from ares_tools.core import toml_render
from ares_tools.core.errors import FileIOError, InputError, UsageError
from ares_tools.core.fs import backup_file, write_text
from ares_tools.core.schemas import CONFIG_CHECK_SCHEMA

__all__ = [
    "DERIVE_FIXED_POTENTIAL",
    "DERIVE_SELF_CONTAINED",
    "DERIVE_TASKS",
    "ApplyResult",
    "ConfigCheckReport",
    "ConfigIssue",
    "INIT_CELL_DOFREE",
    "INIT_DFTU_FORMULATIONS",
    "INIT_DFTU_PROJECTORS",
    "INIT_NSPIN",
    "INIT_TASKS",
    "NSCF_TASKS",
    "INIT_VDW_RECIPES",
    "INIT_XC_BACKENDS",
    "OPTICS_BROADENING_DEFAULT",
    "OPTICS_NPOINTS_DEFAULT",
    "OPTICS_OMEGA_MAX_DEFAULT",
    "PAO_ACBN0_RESTART_OPTIONS",
    "PAO_BASIS_OPTIONS",
    "PAO_SHIFT_OPTIONS",
    "build_init_config",
    "build_derived_config",
    "build_pao_config",
    "check_config_document",
    "generate_pao_config",
    "check_config",
    "apply_fragment",
    "derive_config",
    "load",
    "render_toml",
    "render_commented_toml",
    "resolve_init_structure",
    "source_structure_path",
    "write_init_config",
]

DERIVE_TASKS = (
    "scf",
    "relax",
    "vc-relax",
    "md",
    "nscf",
    "bands",
    "dos",
    "pdos",
    "optics",
    "pao",
)
DERIVE_SELF_CONTAINED = ("scf", "relax", "vc-relax", "md")
DERIVE_FIXED_POTENTIAL = ("nscf", "bands", "dos", "pdos", "optics", "pao")
INIT_TASKS = ("scf", "relax", "vc-relax", "md")
NSCF_TASKS = ("nscf", "bands", "dos", "pdos", "optics")
INIT_NSPIN = (1, 2, 4)
INIT_CELL_DOFREE = tuple(word for _code, word in vocabulary.ENUM_TABLES["cell.cell_dofree"])
OPTICS_OMEGA_MAX_DEFAULT = 1.102479665270
OPTICS_NPOINTS_DEFAULT = 600
OPTICS_BROADENING_DEFAULT = 0.004997907816
PAO_BASIS_OPTIONS = tuple(word for _code, word in vocabulary.ENUM_TABLES["pao.pao_basis"])
PAO_SHIFT_OPTIONS = tuple(word for _code, word in vocabulary.ENUM_TABLES["pao.pao_shift"])
PAO_ACBN0_RESTART_OPTIONS = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["pao.pao_acbn0_restart"]
)
_PAO_BOOLEAN_KEYS = frozenset(
    {
        "pao_interp",
        "pao_acbn0",
        "pao_eacbn0",
        "pao_hubbard_card",
    }
)
_PAO_OPTION_KEYS = frozenset(
    _PAO_BOOLEAN_KEYS
    | {
        "pao_basis",
        "pao_threshold",
        "pao_shift",
        "pao_nspinor",
        "pao_acbn0_max_iter",
        "pao_acbn0_tol",
        "pao_acbn0_mixing",
        "pao_acbn0_restart",
        "pao_acbn0_restart_dir",
        "pao_eacbn0_max_iter",
        "pao_eacbn0_tol",
        "pao_eacbn0_mixing",
        "pao_eacbn0_v_cutoff",
        "pao_eacbn0_v_init",
        "pao_eacbn0_pairs",
    }
)
INIT_XC_BACKENDS = tuple(word for _code, word in vocabulary.ENUM_TABLES["system.xc_backend"])
INIT_DFTU_FORMULATIONS = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["advanced.dftu.formulation"]
)
INIT_DFTU_PROJECTORS = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["advanced.dftu.projector"][:2]
)
INIT_VDW_RECIPES = vocabulary.VDW_D3_RECIPE_NAMES
_BASIC_SYSTEM_DEFAULTS: Mapping[str, Any] = MappingProxyType(
    {
        "ecutwfc": 0.0,
        "ecutrho": 0.0,
        "nbnd": 0,
        "occupations": "fixed",
        "smearing": "gaussian",
        "degauss": 0.0,
    }
)
_BASIC_ELECTRON_DEFAULTS: Mapping[str, Any] = MappingProxyType(
    {
        "conv_thr": 1.0e-6,
        "electron_maxstep": 100,
        "mixing_beta": 0.7,
    }
)
_IONS_DEFAULTS: Mapping[str, Any] = MappingProxyType(
    {
        "ion_dynamics": "bfgs",
        "nstep": 50,
        "etot_conv_thr": 1.0e-4,
        "force_conv_thr": 1.0e-3,
    }
)
_CELL_DEFAULTS: Mapping[str, Any] = MappingProxyType(
    {
        "cell_dynamics": "bfgs",
        "press": 0.0,
        "cell_conv_thr": 0.5,
        "cell_dofree": "all",
    }
)
_TASK_OUTPUT_DEFAULTS: Mapping[str, Mapping[str, Any]] = MappingProxyType(
    {
        "scf": MappingProxyType({"save_wfc": True, "save_rho": True, "save_eigen": True}),
        "relax": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "write_traj": True,
            }
        ),
        "vc-relax": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "write_traj": True,
            }
        ),
        "md": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": False,
                "write_traj": False,
            }
        ),
        "nscf": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "save_bands": False,
                "save_dos": False,
                "save_optics": False,
                "write_traj": False,
            }
        ),
        "bands": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "save_bands": True,
                "save_dos": False,
                "save_optics": False,
                "write_traj": False,
            }
        ),
        "dos": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "save_bands": False,
                "save_dos": True,
                "save_optics": False,
                "write_traj": False,
            }
        ),
        "pdos": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_eigen": True,
                "save_bands": False,
                "save_dos": True,
                "save_optics": False,
                "write_traj": False,
            }
        ),
        "optics": MappingProxyType(
            {
                "save_wfc": False,
                "save_rho": False,
                "save_bands": False,
                "save_dos": False,
                "save_optics": True,
                "write_traj": False,
            }
        ),
    }
)


def _uses_hybrid_xc(system: Mapping[str, Any]) -> bool:
    return system.get("input_dft") in vocabulary.INPUT_DFT_HYBRID


def _apply_ares_task_defaults(document: dict[str, Any], task: str) -> None:
    """Write the basic ARES settings and task defaults for one generated input."""

    system = _ensure_table(document, "system")
    for key, value in _BASIC_SYSTEM_DEFAULTS.items():
        system.setdefault(key, value)
    electrons = _ensure_table(document, "electrons")
    for key, value in _BASIC_ELECTRON_DEFAULTS.items():
        electrons.setdefault(key, value)
    symmetry = _ensure_table(document, "symmetry")
    if "use_symmetry" not in symmetry:
        symmetry["use_symmetry"] = not _uses_hybrid_xc(system)
    control = _ensure_table(document, "control")
    if task in {"scf", "relax", "vc-relax"}:
        control.setdefault("compute_forces", True)
        control.setdefault("compute_stress", True)
    elif task in DERIVE_FIXED_POTENTIAL:
        control.pop("compute_forces", None)
        control.pop("compute_stress", None)
    if task in {"relax", "vc-relax"}:
        ions = _ensure_table(document, "ions")
        for key, value in _IONS_DEFAULTS.items():
            ions.setdefault(key, value)
    if task == "vc-relax":
        cell = _ensure_table(document, "cell")
        for key, value in _CELL_DEFAULTS.items():
            cell.setdefault(key, value)
    if task == "optics":
        optics = _ensure_table(document, "optics")
        optics.setdefault("omega_max", OPTICS_OMEGA_MAX_DEFAULT)
        optics.setdefault("npoints", OPTICS_NPOINTS_DEFAULT)
        optics.setdefault("broadening", OPTICS_BROADENING_DEFAULT)
    output_defaults = _TASK_OUTPUT_DEFAULTS.get(task)
    if output_defaults is not None:
        output = _ensure_table(document, "output")
        for key, value in output_defaults.items():
            output.setdefault(key, value)
    pao = document.get("pao")
    if (
        isinstance(pao, Mapping)
        and pao.get("pao_sparse", "off") not in ("load", 2)
        and task in {"scf", "nscf", "relax", "vc-relax"}
    ):
        output = _ensure_table(document, "output")
        output["save_wfc"] = True
        output["save_eigen"] = True
        if task in {"scf", "relax", "vc-relax"}:
            output["save_rho"] = True


_DERIVE_SOURCE_NAMES = ("scf.toml", "ares.toml")
_KEY_LINE = re.compile(r"^([A-Z][A-Z0-9_]*) = ")
_FIELD_COMMENTS: Mapping[str, str] = MappingProxyType(
    {
        "CTRL.CALC": (
            "task code: 0=scf, 1=nscf, 2=bands, 3=dos, 4=pdos, 5=relax, "
            "6=vc-relax, 7=md, 10=pao, 11=optics"
        ),
        "CTRL.STRUCT": "structure file, relative to this input",
        "CTRL.PPDIR": "pseudopotential directory, relative to this input",
        "CTRL.PREFIX": "output prefix",
        "CTRL.OUTDIR": "output directory, relative to this input",
        "CTRL.POTSRC": "starting potential source",
        "CTRL.STRESS": "compute stress tensor",
        "SPEC.LABEL": "species label",
        "SPEC.PSEUDO": "pseudopotential file, relative to PPDIR",
        "SPEC.MAG": "initial magnetization",
        "SPEC.ANGLE1": "initial spin direction angle 1 (deg)",
        "SPEC.ANGLE2": "initial spin direction angle 2 (deg)",
        "SYS.NSPIN": "spin channels: 1, 2, or 4",
        "SYS.LSPINORB": "enable spin-orbit coupling",
        "SYS.DFT": "functional name or numeric code",
        "SYS.XCBACK": "XC backend: 0=builtin, 1=libxc",
        "SYS.VDWCORR": "vdW recipe code (1=d2, 2-9: D3/D3M)",
        "SYS.ECUT": "wavefunction cutoff (Ha); 0 uses the UPF recommendation",
        "SYS.ERHO": "density cutoff (Ha); 0 derives from ECUT/UPF",
        "SYS.NBND": "number of bands",
        "SYS.OCC": "occupations: 0=fixed, 1=smearing, 2=tetrahedra, 3=from-input",
        "SYS.SMEAR": (
            "smearing method: 0=gaussian, 1=methfessel-paxton, 2=marzari-vanderbilt, 3=fermi-dirac"
        ),
        "SYS.DEGAUSS": "smearing width (Ha)",
        "SYS.NR1": "FFT grid dimension",
        "SYS.NR2": "FFT grid dimension",
        "SYS.NR3": "FFT grid dimension",
        "SYMMET.SYMM": "use symmetry",
        "ELEC.CONV": "SCF energy convergence threshold (Ha)",
        "ELEC.MAXSCF": "maximum SCF iterations",
        "ELEC.BETA": "charge mixing factor",
        "ELEC.DAVTHR": "Davidson diagonalization threshold",
        "ELEC.DAVDIM": "Davidson subspace dimension",
        "ELEC.SWFC": "starting wavefunction",
        "ION.IONDYN": "ion optimizer: 0=none, 1=bfgs, 2=damp, 3=verlet, 4=langevin",
        "ION.NSTEP": "maximum ionic steps",
        "ION.ETOTTHR": "ionic energy convergence threshold (Ha)",
        "ION.FTHR": "force convergence threshold (Ha/Bohr)",
        "LATT.CELLDYN": "cell optimizer: 0=none, 1=sd, 2=damp-pr, 3=damp-w, 4=bfgs",
        "LATT.PRESS": "target pressure (GPa)",
        "LATT.CTHR": "stress convergence threshold (GPa)",
        "LATT.CELLDOF": "cell degrees of freedom (0=all)",
        "KPTS.KMODE": (
            "k-point mode: 0=gamma, 1=automatic, 2=spacing, 3=explicit, 4=line, 5=reduced"
        ),
        "KPTS.KGRID": "automatic k-point grid",
        "KPTS.KSHIFT": "k-point grid shift",
        "KPTS.KGEN": "reduced k-point generators",
        "KPTS.KSPACING": "k-point spacing (inverse Angstrom)",
        "KPTS.KPOINTS": "explicit k-points and weights",
        "KPTS.NKPTS": "points per path segment",
        "KPTS.KWKPATH": "k-point path nodes",
        "OPT.OMEGAMAX": "maximum photon energy (Ha)",
        "OPT.NEDOS": "number of frequency grid points",
        "OPT.CSHIFT": "interband broadening (Ha)",
        "OUT.SAVEWFC": "save final wavefunction",
        "OUT.SAVERHO": "save final density",
        "OUT.SAVEEIG": "save eigenvalues",
        "OUT.SAVEBANDS": "write the bands file",
        "OUT.SAVEDOS": "write the total DOS file",
        "OUT.SAVEPROJ": "write projected bands/DOS data",
        "OUT.SAVEOPTICS": "write the optics file",
        "OUT.TRAJ": "write ionic trajectory",
        "ADV.DFTU.DFTUON": "enable DFT+U",
        "ADV.DFTU.FORM": "DFT+U formulation: 0=dudarev, 1=liechtenstein",
        "ADV.DFTU.UTPROJ": (
            "DFT+U projector: 0=atomic, 1=ortho-atomic, 2=pseudo, 3=wf, 4=norm-atomic"
        ),
        "ADV.DFTU.VPAIRS": "V-pair file, relative to this input",
        "ADV.DFTU.UHUBB.ATOMS": "1-based atom index",
        "ADV.DFTU.UHUBB.SPECTYPE": "species label",
        "ADV.DFTU.UHUBB.ORBITAL": "Hubbard orbital",
        "ADV.DFTU.UHUBB.U": "Hubbard U (Ha)",
        "ADV.DFTU.UHUBB.J": "Hubbard J (Ha)",
        **PAO_FIELD_COMMENTS,
    }
)


@dataclass(frozen=True)
class ConfigIssue:
    """One stable configuration-check issue."""

    code: str
    path: str
    message: str
    hint: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "path": self.path,
            "message": self.message,
            "hint": self.hint,
        }


@dataclass(frozen=True)
class ConfigCheckReport:
    """Read-only result of a local configuration check."""

    file: Path
    errors: tuple[ConfigIssue, ...]
    warnings: tuple[ConfigIssue, ...]

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": CONFIG_CHECK_SCHEMA,
            "file": str(self.file),
            "ok": self.ok,
            "errors": [issue.as_dict() for issue in self.errors],
            "warnings": [issue.as_dict() for issue in self.warnings],
        }


@dataclass(frozen=True)
class ApplyResult:
    """Outcome of applying a simple-section fragment to an ARES TOML file."""

    target: Path
    fragment: Path
    backup: Path | None
    changed: bool
    diff: str
    warnings: tuple[str, ...] = ()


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
    text = _read_config_text(source)
    return _parse_config_text(text, source)


def _read_config_text(source: Path) -> str:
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
    return text


def _read_exact_text(source: Path) -> str:
    try:
        return source.read_bytes().decode("utf-8")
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


def _parse_config_text(text: str, source: Path) -> dict[str, Any]:

    try:
        document = toml.loads(text)
    except toml.TomlDecodeError:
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


def resolve_init_structure(
    *,
    structure_path: str | Path | None = None,
    outdir: str | Path | None = None,
    prefix: str | None = None,
) -> Path:
    """Resolve the structure used by ``config init`` when it is not explicit."""

    if structure_path is not None:
        return Path(structure_path)
    if outdir is None:
        return Path("ares.cell")

    directory = Path(outdir)
    if not directory.is_dir():
        raise InputError(
            f"final-structure directory {directory} does not exist",
            hint="pass --structure FILE or create the output directory",
        )

    if prefix is not None:
        exact = directory / f"{prefix}.final.cell"
        if exact.is_file():
            return exact
        plain = directory / "final.cell"
        if plain.is_file():
            return plain
        raise InputError(
            f"no final structure for prefix {prefix!r} in {directory}",
            hint="expected <PREFIX>.final.cell or final.cell; pass --structure FILE",
        )

    candidates: list[Path] = []
    plain = directory / "final.cell"
    if plain.is_file():
        candidates.append(plain)
    candidates.extend(path for path in sorted(directory.glob("*.final.cell")) if path.is_file())

    unique: list[Path] = []
    for path in candidates:
        if path not in unique:
            unique.append(path)
    if not unique:
        raise InputError(
            f"no final structure found in {directory}",
            hint="expected <PREFIX>.final.cell or final.cell; pass --structure FILE",
        )
    if len(unique) > 1:
        names = ", ".join(path.name for path in unique)
        raise InputError(
            f"multiple final structures found in {directory}: {names}",
            hint="pass --prefix P to select <P>.final.cell or pass --structure FILE",
        )
    return unique[0]


def source_structure_path(source_path: str | Path) -> Path | None:
    """Resolve the structure referenced by a source ARES configuration."""
    source_file = Path(source_path).resolve()
    document = load(source_file)
    control = document.get("control")
    if not isinstance(control, Mapping):
        return None
    value = control.get("structure")
    if not isinstance(value, str) or not value:
        return None
    return _resolve_path_value(value, source_file.parent)


def build_init_config(
    *,
    task: str,
    structure_path: str | Path,
    output_path: str | Path,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    species: Sequence[str] = (),
    pseudo_dir: str | Path = ".",
    nspin: int | None = None,
    lspinorb: bool = False,
    starting_magnetization: Sequence[str] = (),
    spin_angle: Sequence[str] = (),
    input_dft: str | None = None,
    xc_backend: str | None = None,
    vdw_correction: str | None = None,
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
    cell_dofree: str | None = None,
) -> dict[str, Any]:
    """Build an emitted ARES TOML document for a self-contained task."""

    if task not in INIT_TASKS:
        raise InputError(
            f"unsupported config-init task {task!r}",
            hint="supported tasks: " + ", ".join(INIT_TASKS),
        )
    if cell_dofree is not None:
        if task != "vc-relax":
            raise InputError(
                f"--cell-dofree is only valid with --task vc-relax, got {task!r}",
                hint="generate a vc-relax configuration to set lattice degrees of freedom",
            )
        if cell_dofree not in INIT_CELL_DOFREE:
            raise InputError(
                f"unsupported cell_dofree {cell_dofree!r}",
                hint="supported values: " + ", ".join(INIT_CELL_DOFREE),
            )
    if (kpoints_path is None) == (kpoints_fragment is None):
        raise InputError(
            "config init requires exactly one k-point source",
            hint=(
                "pass --kpoints MODE (gamma, automatic, spacing, reduced, explicit, line) "
                "or --kpoints FILE"
            ),
        )
    if kpoints_path is not None:
        kpoints = _load_fragment(kpoints_path, "kpoints", "--kpoints")
    else:
        if not isinstance(kpoints_fragment, Mapping) or not kpoints_fragment:
            raise InputError("direct k-point fragment must not be empty")
        kpoints = dict(kpoints_fragment)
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
    system: dict[str, Any] = dict(_BASIC_SYSTEM_DEFAULTS)
    if nspin is not None:
        system["nspin"] = nspin
    if lspinorb:
        system["lspinorb"] = True
    system.update(xc)
    if vdw_correction not in (None, "none"):
        if vdw_correction not in INIT_VDW_RECIPES:
            raise InputError(
                f"unsupported vdW correction {vdw_correction!r}",
                hint="supported recipes: " + ", ".join(INIT_VDW_RECIPES),
            )
        system["vdw_correction"] = vocabulary.vdw_recipe_code(vdw_correction)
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
    ions: dict[str, Any] | None = None
    cell: dict[str, Any] | None = None
    output = dict(_TASK_OUTPUT_DEFAULTS[task])
    if task in ("relax", "vc-relax"):
        ions = dict(_IONS_DEFAULTS)
    if task == "vc-relax":
        cell = dict(_CELL_DEFAULTS)
        cell["cell_dofree"] = cell_dofree or "all"
    electrons = dict(_BASIC_ELECTRON_DEFAULTS)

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
    document["symmetry"] = {"use_symmetry": not uses_hybrid}
    document["electrons"] = electrons
    if ions is not None:
        document["ions"] = ions
    if cell is not None:
        document["cell"] = cell
    document["kpoints"] = kpoints
    document["output"] = output
    _apply_ares_task_defaults(document, task)
    return vocabulary.emit_document(document)


def write_init_config(
    *,
    output_path: str | Path,
    force: bool = False,
    comments: bool = True,
    protected_input_paths: Sequence[str | Path] = (),
    **options: Any,
) -> Path:
    """Write an initial ARES configuration atomically, refusing overwrite by default.

    Pass ``comments=False`` to write plain TOML without field comments.
    """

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
    kpoints_option = options.get("kpoints_path")
    if kpoints_option is not None and output == Path(kpoints_option).resolve():
        raise FileIOError(
            "refusing to overwrite the k-points fragment file",
            hint="choose a different --output path",
        )
    for input_path in protected_input_paths:
        if output == Path(input_path).resolve():
            raise FileIOError(
                "refusing to overwrite an input file",
                hint="choose a different --output path",
            )
    document = build_init_config(output_path=output, **options)
    text = _render_commented_toml(document) if comments else _render_toml(document)
    write_text(output, text, force=force)
    return output


def build_derived_config(
    *,
    source_path: str | Path,
    task: str,
    output_path: str | Path,
    structure_path: str | Path | None = None,
    species: Sequence[str] = (),
    pseudo_dir: str | Path | None = None,
    input_dft: str | None = None,
    xc_backend: str | None = None,
    nspin: int | None = None,
    ecut: float | None = None,
    erho: float | None = None,
    fft_grid: Sequence[int] | None = None,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    protected_input_paths: Sequence[str | Path] = (),
    nbnd: int | None = None,
    optics_path: str | Path | None = None,
    optics_omega_max: float | None = None,
    optics_npoints: int | None = None,
    optics_broadening: float | None = None,
    cell_dofree: str | None = None,
    pao_options: Mapping[str, Any] | None = None,
    pao_intent: str | None = None,
    attach_pao: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Build a target-task ARES document from an existing input."""

    if task not in DERIVE_TASKS:
        raise InputError(
            f"unsupported config-derive task {task!r}",
            hint="supported tasks: " + ", ".join(DERIVE_TASKS),
        )
    source_file = Path(source_path).resolve()
    output = Path(output_path).resolve()
    if output == source_file:
        raise FileIOError(
            "refusing to overwrite the source configuration file",
            hint="choose a different --output path",
        )

    source = load(source_file)
    pao_rules.reject_removed_pao_keys(source.get("pao"))
    source_dir = source_file.parent
    output_dir = output.parent
    source_input_paths = _document_input_paths(source, source_dir)
    source_calculation = _source_calculation(source)
    if task in DERIVE_FIXED_POTENTIAL and source_calculation != "scf":
        raise InputError(
            f"fixed-potential task {task!r} requires an SCF source, "
            f"but the source calculation is {source_calculation!r}",
            hint="generate and run a new SCF input, then derive from that configuration",
        )

    notices: list[str] = []
    if kpoints_path is not None and kpoints_fragment is not None:
        raise InputError(
            "pass either a k-point fragment path or direct k-point values, not both",
            hint="choose --kpoints FILE or --kpoints MODE with its options",
        )
    pao_attached = task == "pao" or (task == "nscf" and (attach_pao or bool(pao_options)))
    if pao_intent is not None and task != "pao":
        raise InputError("--pao-intent is only valid with --task pao")
    if task == "pao" and (kpoints_path is not None or kpoints_fragment is not None):
        raise InputError(
            "--kpoints is not supported with --task pao",
            hint="PAO uses the source SCF k-point sampling",
        )
    if task not in {"pao", "nscf"} and (attach_pao or bool(pao_options)):
        raise InputError(
            "PAO options are only valid with --task pao or --task nscf --attach-pao",
            hint="generate a PAO target or attach the PAO block to an NSCF input",
        )
    if attach_pao and task == "pao":
        # The PAO target always includes the block; accept the redundant flag.
        pass
    if pao_attached:
        source_control = source.get("control")
        if isinstance(source_control, Mapping) and source_control.get("disk_io") == "none":
            raise InputError(
                "PAO input requires source disk_io other than none",
                hint="set disk_io to low or another file-writing mode",
            )
        if task == "pao":
            source_output = source.get("output")
            if isinstance(source_output, Mapping):
                if source_output.get("save_wfc") is False:
                    raise InputError(
                        "PAO target requires the source SCF to save wavefunctions",
                        hint="drop [OUT] save_wfc = false and rerun SCF",
                    )
                if source_output.get("save_eigen") is False:
                    raise InputError(
                        "PAO target requires the source SCF to save eigenvalues",
                        hint="drop [OUT] save_eigen = false and rerun SCF",
                    )
    if source.get("output"):
        notices.append(
            "the source [OUT] section is not inherited; the target uses ARES task-default outputs"
        )

    document = copy.deepcopy(source)
    document.pop("output", None)
    _rebase_derived_source_paths(document, source_dir, output_dir)

    state_overrides = [
        option
        for option, present in (
            ("--structure", structure_path is not None),
            ("--species", bool(species)),
            ("--pseudo-dir", pseudo_dir is not None),
            ("--input-dft", input_dft is not None),
            ("--xc-backend", xc_backend is not None),
            ("--nspin", nspin is not None),
            ("--ecut", ecut is not None),
            ("--erho", erho is not None),
            ("--fft-grid", fft_grid is not None),
        )
        if present
    ]
    if task in DERIVE_FIXED_POTENTIAL and state_overrides:
        raise InputError(
            f"fixed-potential task {task!r} does not allow source-state overrides: "
            + ", ".join(state_overrides),
            hint="generate and run a new SCF input before deriving this target",
        )
    if task != "optics" and optics_path is not None:
        raise InputError(
            "--optics-file is only valid with --task optics",
            hint="use --kpoints for the target k-point sampling",
        )
    direct_optics = (
        optics_omega_max is not None or optics_npoints is not None or optics_broadening is not None
    )
    if direct_optics:
        if task != "optics":
            raise InputError(
                "direct optics options are only valid with --task optics",
                hint="use --optics-file or --kpoints for other targets",
            )
        if optics_path is not None:
            raise InputError(
                "--optics-file cannot be combined with direct optics options",
                hint="choose either an optics fragment or direct optics values",
            )
    if task == "optics":
        existing_optics = document.get("optics")
        if isinstance(existing_optics, Mapping):
            _reject_legacy_optics(existing_optics, "source [OPT]")
    if optics_omega_max is not None:
        _require_positive_finite(optics_omega_max, "--optics-omega-max")
    if optics_broadening is not None:
        _require_positive_finite(optics_broadening, "--optics-broadening")
    if optics_npoints is not None and (
        isinstance(optics_npoints, bool)
        or not isinstance(optics_npoints, int)
        or optics_npoints < 2
    ):
        raise InputError("--optics-npoints must be an integer >= 2")
    if cell_dofree is not None:
        if task != "vc-relax":
            raise InputError(
                f"--cell-dofree is only valid with --task vc-relax, got {task!r}",
                hint="use a vc-relax target to change lattice degrees of freedom",
            )
        if cell_dofree not in INIT_CELL_DOFREE:
            raise InputError(
                f"unsupported cell_dofree {cell_dofree!r}",
                hint="supported values: " + ", ".join(INIT_CELL_DOFREE),
            )

    control = _ensure_table(document, "control")
    control["calculation"] = task
    if task in DERIVE_FIXED_POTENTIAL:
        control["startingpot"] = "file"

    target_structure: Structure | None = None
    if structure_path is not None:
        target_structure_file = Path(structure_path).resolve()
        target_structure = read_structure(target_structure_file)
        control["structure"] = _relative_path(target_structure_file, output_dir)
    if species:
        if target_structure is None:
            structure_value = control.get("structure")
            if not isinstance(structure_value, str) or not structure_value:
                raise InputError(
                    "--species requires a structure to validate labels",
                    hint="pass --structure FILE",
                )
            target_structure_file = _resolve_path_value(structure_value, output_dir)
            target_structure = read_structure(target_structure_file)
        document["species"] = _replace_species(
            document.get("species"),
            species,
            target_structure,
        )
    elif target_structure is not None:
        _validate_existing_species(document.get("species"), target_structure)

    if pseudo_dir is not None:
        if not isinstance(pseudo_dir, (str, Path)) or str(pseudo_dir) == "":
            raise InputError("pseudo directory must not be empty")
        control["pseudo_dir"] = _relative_path(Path(pseudo_dir).resolve(), output_dir)

    if input_dft is not None or xc_backend is not None:
        system = _ensure_table(document, "system")
        _apply_xc_overrides(system, input_dft, xc_backend)
    if nspin is not None:
        if isinstance(nspin, bool) or not isinstance(nspin, int) or nspin not in INIT_NSPIN:
            raise InputError(
                f"unsupported NSPIN value {nspin!r}",
                hint="NSPIN must be 1, 2, or 4",
            )
        _ensure_table(document, "system")["nspin"] = nspin
    if ecut is not None:
        _ensure_table(document, "system")["ecutwfc"] = _nonnegative_finite(
            ecut,
            "--ecut",
        )
    if erho is not None:
        _ensure_table(document, "system")["ecutrho"] = _nonnegative_finite(
            erho,
            "--erho",
        )
    if fft_grid is not None:
        grid = _fft_grid(fft_grid)
        system = _ensure_table(document, "system")
        system["nr1"] = grid[0]
        system["nr2"] = grid[1]
        system["nr3"] = grid[2]
    if nbnd is not None:
        if isinstance(nbnd, bool) or not isinstance(nbnd, int) or nbnd < 1:
            raise InputError(
                "--nbnd must be a positive integer",
                hint="do not use --nbnd 0; omit it to inherit the source value",
            )
        _ensure_table(document, "system")["nbnd"] = nbnd

    if kpoints_path is not None:
        kpoints_fragment = _load_fragment(kpoints_path, "kpoints", "--kpoints")
    if kpoints_fragment is not None:
        document["kpoints"] = kpoints_fragment
    if task in ("nscf", "bands"):
        if kpoints_fragment is None:
            raise InputError(
                f"target task {task!r} requires --kpoints",
                hint="pass --kpoints line|explicit with its options or a k-point fragment FILE",
            )
    if task == "bands":
        mode = kpoints_fragment.get("mode")
        if mode not in ("line", "explicit"):
            raise InputError(
                f"target task {task!r} requires line or explicit k-points",
                hint="use --kpoints line with --path/--npoints or --kpoints explicit with --points",
            )
    if (
        task in ("dos", "pdos", "optics")
        and kpoints_fragment is not None
        and kpoints_fragment.get("mode") == "line"
    ):
        notices.append(
            "line k-point mode is only accepted by ARES for bands or nscf; "
            f"task {task!r} may be rejected"
        )

    if optics_path is not None:
        document["optics"] = _load_fragment(optics_path, "optics", "--optics-file")
        _reject_legacy_optics(document["optics"], "--optics-file")
    if direct_optics:
        existing = document.get("optics")
        optics_document = dict(existing) if isinstance(existing, Mapping) else {}
        if optics_omega_max is not None:
            optics_document["omega_max"] = optics_omega_max
        if optics_npoints is not None:
            optics_document["npoints"] = optics_npoints
        if optics_broadening is not None:
            optics_document["broadening"] = optics_broadening
        document["optics"] = optics_document
    if cell_dofree is not None:
        _ensure_table(document, "cell")["cell_dofree"] = cell_dofree

    if pao_attached:
        pao_document = document.get("pao")
        merged_pao = dict(pao_document) if isinstance(pao_document, Mapping) else {}
        normalized_pao = _rebase_pao_paths(
            _normalize_pao_options(pao_options),
            output.parent,
        )
        merged_pao.update(normalized_pao)
        effective_pao_intent = pao_intent or ("projection" if task == "nscf" else None)
        pao_rules.apply_pao_model_defaults(merged_pao, intent=effective_pao_intent)
        _validate_pao_dependencies(merged_pao)
        if pao_intent is not None:
            pao_rules.validate_pao_model_intent(merged_pao, pao_intent)
        if pao_rules.pao_has_property_tasks(merged_pao) and not merged_pao.get("pao_interp", False):
            raise InputError(
                "PAO properties for the ares program require pao_interp = true",
                hint="enable --pao-interp",
            )
        document["pao"] = merged_pao
    _apply_ares_task_defaults(document, task)
    if task == "md":
        notices.append("current ARES rejects the md task; the generated template is not runnable")
    if task in DERIVE_FIXED_POTENTIAL and nbnd is None:
        notices.append(
            "no --nbnd specified; check the empty-band count (NBND is not increased automatically)"
        )
    for path in vocabulary.unknown_fields(document):
        notices.append(f"unknown field {path!r} preserved")

    target_input_paths = _document_input_paths(document, output_dir)
    fragment_paths = [
        Path(path).resolve() for path in (kpoints_path, optics_path) if path is not None
    ]
    fragment_paths.extend(Path(path).resolve() for path in protected_input_paths)
    _guard_derived_output(
        output,
        source_file,
        source_input_paths,
        target_input_paths,
        fragment_paths,
    )
    return vocabulary.emit_document(document), notices


def derive_config(
    *,
    task: str,
    source_path: str | Path | None = None,
    output_path: str | Path | None = None,
    structure_path: str | Path | None = None,
    species: Sequence[str] = (),
    pseudo_dir: str | Path | None = None,
    input_dft: str | None = None,
    xc_backend: str | None = None,
    nspin: int | None = None,
    ecut: float | None = None,
    erho: float | None = None,
    fft_grid: Sequence[int] | None = None,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    protected_input_paths: Sequence[str | Path] = (),
    nbnd: int | None = None,
    optics_path: str | Path | None = None,
    optics_omega_max: float | None = None,
    optics_npoints: int | None = None,
    optics_broadening: float | None = None,
    cell_dofree: str | None = None,
    pao_options: Mapping[str, Any] | None = None,
    pao_intent: str | None = None,
    attach_pao: bool = False,
    force: bool = False,
    dry_run: bool = False,
    comments: bool = True,
) -> tuple[Path, list[str]]:
    """Write a derived ARES configuration atomically and return its notices.

    Pass ``comments=False`` to write plain TOML without field comments.
    """

    if source_path is None:
        for candidate in _DERIVE_SOURCE_NAMES:
            if Path(candidate).is_file():
                source_path = candidate
                break
        else:
            raise FileIOError(
                "no source configuration found",
                hint="pass --from SOURCE_TOML; looked for scf.toml and ares.toml",
            )
    if output_path is None:
        output_path = f"{task}.toml"
    if str(output_path) == "-":
        raise UsageError(
            "configuration output must be a file path",
            hint="use -o FILE; configuration output is not written to stdout",
        )
    output = Path(output_path).resolve()
    document, notices = build_derived_config(
        source_path=source_path,
        task=task,
        output_path=output,
        structure_path=structure_path,
        species=species,
        pseudo_dir=pseudo_dir,
        input_dft=input_dft,
        xc_backend=xc_backend,
        nspin=nspin,
        ecut=ecut,
        erho=erho,
        fft_grid=fft_grid,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=protected_input_paths,
        nbnd=nbnd,
        optics_path=optics_path,
        optics_omega_max=optics_omega_max,
        optics_npoints=optics_npoints,
        optics_broadening=optics_broadening,
        cell_dofree=cell_dofree,
        pao_options=pao_options,
        pao_intent=pao_intent,
        attach_pao=attach_pao,
    )
    if not dry_run:
        text = _render_commented_toml(document) if comments else _render_toml(document)
        write_text(output, text, force=force)
    return output, notices


def _prepare_pao_config(
    *,
    source_path: str | Path,
    output_path: str | Path | None = None,
    overrides: Mapping[str, Any] | None = None,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    protected_input_paths: Sequence[str | Path] = (),
) -> tuple[Path, dict[str, Any], list[str]]:
    source_file = Path(source_path).resolve()
    if output_path is None:
        output_path = "pao_properties.toml"
    if str(output_path) == "-":
        raise UsageError(
            "PAO input output must be a file path",
            hint="use -o FILE",
        )
    output = Path(output_path).resolve()
    if output == source_file:
        raise FileIOError(
            "refusing to overwrite the source PAO model input",
            hint="choose a different --output path",
        )
    if kpoints_path is not None and kpoints_fragment is not None:
        raise InputError(
            "pass either a k-point fragment path or direct k-point values, not both",
            hint="choose --kpoints FILE or --kpoints MODE with its options",
        )
    source_dir = source_file.parent
    output_dir = output.parent
    document = load(source_file)
    source_pao = pao_rules.check_pao_model_source(document)
    source_input_paths = _document_input_paths(document, source_dir)
    source_input_paths.extend(Path(path).resolve() for path in protected_input_paths)
    explicit_kpoints: Mapping[str, Any] | None = None
    if kpoints_path is not None:
        explicit_kpoints = _load_fragment(kpoints_path, "kpoints", "--kpoints")
        source_input_paths.append(Path(kpoints_path).resolve())
    elif kpoints_fragment is not None:
        if not isinstance(kpoints_fragment, Mapping) or not kpoints_fragment:
            raise InputError("--kpoints fragment must not be empty")
        explicit_kpoints = dict(kpoints_fragment)
    control = document.get("control")
    if control is None:
        control = {}
    if not isinstance(control, Mapping):
        raise InputError(f"configuration file {source_file}: field 'control' must be a table")
    prefix = _pao_control_text(control, "prefix", "ares", source_file)
    outdir_text = _pao_control_text(control, "outdir", "./", source_file)
    source_outdir = _resolve_path_value(outdir_text, source_dir)
    snapshot_path = source_outdir / f"{prefix}.input.toml"
    if output == snapshot_path:
        raise FileIOError(
            "refusing to overwrite the source run snapshot",
            hint="choose a different --output path",
        )
    source_input_paths.append(snapshot_path)
    _rebase_pao_path_values(source_pao, source_dir, output_dir)
    notices: list[str] = []
    removed = sorted(set(source_pao) & (pao_rules.PAO_ASSEMBLY_KEYS | pao_rules.PAO_RUN_ONLY_KEYS))
    if removed:
        notices.append(
            "ares-pao property input drops source projection/U/V keys: " + ", ".join(removed)
        )
    normalized_overrides = dict(overrides or {})
    _rebase_pao_path_values(normalized_overrides, Path.cwd(), output_dir)
    merged = pao_rules.merge_pao_properties(
        source_pao,
        overrides=normalized_overrides,
    )
    target: dict[str, Any] = {
        "control": {
            "calculation": "pao",
            "prefix": prefix,
            "outdir": _relative_path(source_outdir, output_dir),
        },
        "pao": merged,
    }
    if explicit_kpoints is not None:
        if merged.get("pao_bands") is not True:
            raise InputError(
                "--kpoints is only used with pao_bands",
                hint="enable pao_bands or omit the k-point setting",
            )
        if explicit_kpoints.get("mode") != "line":
            raise InputError(
                "pao_bands requires a line [kpoints] path",
                hint=(
                    "use --kpoints line with --path/--path-file, or a [kpoints] fragment "
                    "with mode = line"
                ),
            )
        target["kpoints"] = copy.deepcopy(dict(explicit_kpoints))
    elif merged.get("pao_bands") is True:
        target["kpoints"] = _pao_band_kpoints(
            document,
            prefix=prefix,
            outdir_path=source_outdir,
        )
    for path in vocabulary.unknown_fields(target):
        notices.append(f"unknown field {path!r} preserved")
    target_input_paths = _document_input_paths(target, output_dir)
    _guard_derived_output(
        output,
        source_file,
        source_input_paths,
        target_input_paths,
        [],
    )
    return output, vocabulary.emit_document(target), notices


def _pao_control_text(
    control: Mapping[str, Any],
    key: str,
    default: str,
    source_file: Path,
) -> str:
    value = control.get(key, default)
    if not isinstance(value, str) or not value:
        raise InputError(
            f"configuration file {source_file}: field control.{key} must be a non-empty string"
        )
    return value


def _pao_band_kpoints(
    document: Mapping[str, Any],
    *,
    prefix: str,
    outdir_path: Path,
) -> dict[str, Any]:
    kpoints = document.get("kpoints")
    if kpoints is None and pao_rules.is_minimal_pao_input(document):
        snapshot = outdir_path / f"{prefix}.input.toml"
        if snapshot.is_file():
            snapshot_kpoints = load(snapshot).get("kpoints")
            if snapshot_kpoints is not None:
                kpoints = snapshot_kpoints
        if kpoints is None:
            raise InputError(
                "pao_bands requires a line [kpoints] path",
                hint=(
                    f"no [kpoints] in the source input or in its snapshot {snapshot}; "
                    "pass --kpoints line with --path/--path-file, or provide a line k path"
                ),
            )
    if not isinstance(kpoints, Mapping) or kpoints.get("mode") != "line":
        raise InputError(
            "pao_bands requires a line [kpoints] path",
            hint=(
                "pass --kpoints line with --path/--path-file, or use a source input with a "
                "line k path; ARES2026 only writes PAO bands along mode = line"
            ),
        )
    return copy.deepcopy(dict(kpoints))


def build_pao_config(
    *,
    source_path: str | Path,
    output_path: str | Path | None = None,
    overrides: Mapping[str, Any] | None = None,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    protected_input_paths: Sequence[str | Path] = (),
) -> tuple[dict[str, Any], list[str]]:
    """Build a PAO property input from an existing PAO model without writing it."""

    _output, document, notices = _prepare_pao_config(
        source_path=source_path,
        output_path=output_path,
        overrides=overrides,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=protected_input_paths,
    )
    return document, notices


def generate_pao_config(
    *,
    source_path: str | Path,
    output_path: str | Path | None = None,
    overrides: Mapping[str, Any] | None = None,
    kpoints_path: str | Path | None = None,
    kpoints_fragment: Mapping[str, Any] | None = None,
    protected_input_paths: Sequence[str | Path] = (),
    force: bool = False,
    dry_run: bool = False,
    comments: bool = True,
) -> tuple[Path, list[str]]:
    """Generate a PAO property input from an existing PAO model.

    Pass ``comments=False`` to write plain TOML without field comments.
    """

    output, document, notices = _prepare_pao_config(
        source_path=source_path,
        output_path=output_path,
        overrides=overrides,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=protected_input_paths,
    )
    if not dry_run:
        text = _render_commented_toml(document) if comments else _render_toml(document)
        write_text(output, text, force=force)
    return output, notices


def apply_fragment(
    target: str | Path,
    fragment: str | Path,
    *,
    replace: bool = False,
    dry_run: bool = False,
) -> ApplyResult:
    """Merge simple top-level sections into an existing ARES TOML file."""

    target_path = Path(target).resolve()
    fragment_path = Path(fragment).resolve()
    target_text = _read_exact_text(target_path)
    fragment_text = _read_config_text(fragment_path)
    _parse_config_text(target_text, target_path)
    fragment_document = _parse_config_text(fragment_text, fragment_path)
    warnings = _validate_fragment_document(fragment_document, fragment_path)
    sections = _fragment_sections(fragment_document)
    merged = _merge_fragment_sections(target_text, sections, replace=replace)
    _parse_config_text(merged, target_path)
    diff = _unified_diff(target_text, merged, target_path)
    changed = merged != target_text
    backup: Path | None = None
    if changed and not dry_run:
        backup = backup_file(target_path)
        write_text(target_path, merged, force=True)
    return ApplyResult(
        target=target_path,
        fragment=fragment_path,
        backup=backup,
        changed=changed,
        diff=diff,
        warnings=warnings,
    )


@dataclass(frozen=True)
class _FragmentSection:
    identity: str
    header: str
    text: str


@dataclass(frozen=True)
class _TargetHeader:
    line: int
    kind: str
    name: str | None


_ROOT_CANONICALS = frozenset(canonical for _upper, canonical in vocabulary.NAME_TABLE[""])
_ROOT_TABLE_ARRAYS = frozenset({"species"})


def _validate_fragment_document(
    document: Mapping[str, Any],
    source: Path,
) -> tuple[str, ...]:
    if not document:
        raise InputError(
            f"configuration fragment {source}: no top-level table sections found",
            hint="provide one or more simple top-level TOML sections",
        )
    for key, value in document.items():
        if not isinstance(value, Mapping):
            raise InputError(
                f"configuration fragment {source}: root key {key!r} is not a table section",
                hint="only simple top-level table sections are supported",
            )
        if key in _ROOT_TABLE_ARRAYS:
            raise InputError(
                f"configuration fragment {source}: section {key!r} is an array-of-tables scope",
                hint="array-of-tables sections are not merged by config apply",
            )
        if any(_contains_table_structure(item) for item in value.values()):
            raise InputError(
                f"configuration fragment {source}: section {key!r} contains a nested, "
                "array-of-tables or inline table",
                hint="flatten or merge nested tables manually",
            )
    return tuple(
        f"unknown fragment field {path!r} preserved" for path in vocabulary.unknown_fields(document)
    )


def _contains_table_structure(value: Any) -> bool:
    if isinstance(value, Mapping):
        return True
    if isinstance(value, list):
        return any(_contains_table_structure(item) for item in value)
    return False


def _fragment_sections(document: Mapping[str, Any]) -> list[_FragmentSection]:
    emitted = vocabulary.emit_document(document)
    sections: list[_FragmentSection] = []
    for key in document:
        known = key in _ROOT_CANONICALS
        header = vocabulary.uppercase_name("", key) if known else key
        emitted_section = emitted.get(header)
        if emitted_section is None:
            raise InputError(f"cannot render configuration fragment section {key!r}")
        section_text = toml.dumps({header: emitted_section}).rstrip() + "\n"
        sections.append(_FragmentSection(identity=key, header=header, text=section_text))
    return sections


def _parse_header_line(line: str) -> tuple[str, str | None] | None:
    stripped = line.lstrip()
    if not stripped.startswith("["):
        return None
    if stripped.startswith("[["):
        if re.match(r"^\[\[.*\]\]\s*(?:#.*)?$", stripped):
            return ("array", None)
        return ("other", None)
    match = re.match(r"^\[\s*([A-Za-z0-9_-]+)\s*\]\s*(?:#.*)?$", stripped)
    if match:
        return ("table", match.group(1))
    return ("other", None)


def _scan_toml_headers(lines: Sequence[str]) -> list[_TargetHeader]:
    headers: list[_TargetHeader] = []
    in_ml_basic = False
    in_ml_literal = False
    in_basic = False
    in_literal = False
    array_depth = 0
    inline_depth = 0
    for index, line in enumerate(lines):
        content = line[:-1] if line.endswith("\n") else line
        if content.endswith("\r"):
            content = content[:-1]
        if (
            not in_ml_basic
            and not in_ml_literal
            and not in_basic
            and not in_literal
            and array_depth == 0
            and inline_depth == 0
        ):
            parsed = _parse_header_line(content)
            if parsed is not None:
                headers.append(_TargetHeader(index, parsed[0], parsed[1]))
                continue
        position = 0
        while position < len(content):
            if in_ml_basic:
                found = content.find('"""', position)
                if found < 0:
                    break
                backslashes = 0
                cursor = found - 1
                while cursor >= 0 and content[cursor] == "\\":
                    backslashes += 1
                    cursor -= 1
                if backslashes % 2:
                    position = found + 3
                    continue
                in_ml_basic = False
                position = found + 3
                continue
            if in_ml_literal:
                found = content.find("'''", position)
                if found < 0:
                    break
                in_ml_literal = False
                position = found + 3
                continue
            if in_basic:
                char = content[position]
                if char == "\\":
                    position += 2
                elif char == '"':
                    in_basic = False
                    position += 1
                else:
                    position += 1
                continue
            if in_literal:
                found = content.find("'", position)
                if found < 0:
                    break
                in_literal = False
                position = found + 1
                continue
            char = content[position]
            if char == "#":
                break
            if content.startswith('"""', position):
                in_ml_basic = True
                position += 3
                continue
            if content.startswith("'''", position):
                in_ml_literal = True
                position += 3
                continue
            if char == '"':
                in_basic = True
                position += 1
                continue
            if char == "'":
                in_literal = True
                position += 1
                continue
            if char == "[":
                array_depth += 1
            elif char == "]":
                array_depth = max(0, array_depth - 1)
            elif char == "{":
                inline_depth += 1
            elif char == "}":
                inline_depth = max(0, inline_depth - 1)
            position += 1
        in_basic = False
        in_literal = False
    return headers


def _target_section_identity(name: str) -> str | None:
    try:
        canonical = vocabulary.canonical_name("", name)
    except InputError:
        return name
    if canonical in _ROOT_TABLE_ARRAYS:
        return None
    return canonical


def _target_simple_sections(
    lines: Sequence[str],
    headers: Sequence[_TargetHeader],
) -> dict[str, tuple[int, int]]:
    sections: dict[str, tuple[int, int]] = {}
    for index, header in enumerate(headers):
        if header.kind != "table" or header.name is None:
            continue
        identity = _target_section_identity(header.name)
        if identity is None:
            continue
        if identity in sections:
            raise InputError(
                f"target configuration has duplicate top-level section {identity!r}",
                hint="keep only one spelling for a section",
            )
        end = headers[index + 1].line if index + 1 < len(headers) else len(lines)
        sections[identity] = (header.line, end)
    return sections


def _is_trivia_line(line: str) -> bool:
    stripped = line.strip()
    return not stripped or stripped.startswith("#")


def _trim_section_end(lines: Sequence[str], start: int, end: int) -> int:
    trim = end
    while trim > start + 1 and _is_trivia_line(lines[trim - 1]):
        trim -= 1
    return trim


def _merge_fragment_sections(
    target_text: str,
    sections: Sequence[_FragmentSection],
    *,
    replace: bool,
) -> str:
    lines = target_text.splitlines(keepends=True)
    headers = _scan_toml_headers(lines)
    existing = _target_simple_sections(lines, headers)
    replacements: list[tuple[int, int, str]] = []
    appended: list[_FragmentSection] = []
    for section in sections:
        if section.identity not in existing:
            appended.append(section)
            continue
        if not replace:
            raise InputError(
                f"section [{section.header}] already exists",
                hint="pass --replace to replace an existing simple top-level section",
            )
        start, end = existing[section.identity]
        replacements.append((start, _trim_section_end(lines, start, end), section.text))
    for start, end, text in sorted(replacements, key=lambda item: item[0], reverse=True):
        lines[start:end] = text.splitlines(keepends=True)
    merged = "".join(lines)
    if appended:
        if merged and not merged.endswith(("\n", "\r")):
            merged += "\n"
        merged += "".join(section.text for section in appended)
    return merged


def _unified_diff(original: str, updated: str, target: Path) -> str:
    return "".join(
        unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"{target} (before)",
            tofile=f"{target} (after)",
        )
    )


def _check_normalized_document(
    document: Mapping[str, Any],
    file: Path,
) -> ConfigCheckReport:
    errors: list[ConfigIssue] = []
    warnings: list[ConfigIssue] = []
    for field_path in vocabulary.unknown_fields(document):
        warnings.append(
            ConfigIssue(
                "unknown_field",
                field_path,
                "field is not recognized by the current ARES vocabulary",
            )
        )

    _check_top_level_tables(document, errors)
    if not pao_rules.is_minimal_pao_input(document):
        _check_species(document, errors)
    _check_control(document, errors)
    _check_system(document, errors)
    _check_numeric_sections(document, errors)
    _check_kpoints(document, errors)
    _check_dftu(document, errors)
    _check_spin_and_xc(document, errors)
    _check_task_consistency(document, errors, warnings)
    return ConfigCheckReport(file, tuple(errors), tuple(warnings))


def check_config(path: str | Path) -> ConfigCheckReport:
    """Run the documented local checks without invoking ARES."""

    file = Path(path).resolve()
    try:
        document = load(file)
    except InputError as error:
        return ConfigCheckReport(
            file,
            (ConfigIssue("invalid_input", "$", error.message, error.hint),),
            (),
        )
    return _check_normalized_document(document, file)


def check_config_document(
    document: Mapping[str, Any],
    *,
    source: str | Path = "<memory>",
) -> ConfigCheckReport:
    """Run the documented local checks on an in-memory ARES document."""

    file = Path(source)
    try:
        normalized = vocabulary.normalize_document(document)
    except InputError as error:
        return ConfigCheckReport(
            file,
            (ConfigIssue("invalid_input", "$", error.message, error.hint),),
            (),
        )
    return _check_normalized_document(normalized, file)


_TOP_LEVEL_TABLES = (
    "symmetry",
    "wannier",
    "parallel",
)
_KNOWN_KPOINT_FIELDS = frozenset(
    {"mode", "grid", "shift", "spacing", "points", "npoints", "path", "generators"}
)
_KPOINT_ALLOWED_FIELDS = {
    "gamma": frozenset({"mode"}),
    "automatic": frozenset({"mode", "grid", "shift"}),
    "spacing": frozenset({"mode", "spacing", "shift"}),
    "reduced": frozenset({"mode", "generators", "shift"}),
    "explicit": frozenset({"mode", "points"}),
    "line": frozenset({"mode", "npoints", "path"}),
}


def _check_top_level_tables(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    for name in _TOP_LEVEL_TABLES:
        if name in document and not isinstance(document[name], Mapping):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    name,
                    f"{name} must be a TOML table",
                )
            )


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _mapping_at(
    document: Mapping[str, Any],
    key: str,
    errors: list[ConfigIssue],
    path: str | None = None,
) -> Mapping[str, Any] | None:
    value = document.get(key)
    if value is None:
        return None
    if not isinstance(value, Mapping):
        errors.append(
            ConfigIssue(
                "invalid_type",
                path or key,
                f"{path or key} must be a TOML table",
            )
        )
        return None
    return value


def _check_string_field(
    table: Mapping[str, Any],
    key: str,
    path: str,
    errors: list[ConfigIssue],
    *,
    nonempty: bool = False,
) -> None:
    if key not in table:
        return
    value = table[key]
    if not isinstance(value, str):
        errors.append(ConfigIssue("invalid_type", path, f"{path} must be a string"))
        return
    if nonempty and not value:
        errors.append(ConfigIssue("empty", path, f"{path} must not be empty"))


def _check_number_field(
    table: Mapping[str, Any],
    key: str,
    path: str,
    errors: list[ConfigIssue],
    *,
    integer: bool = False,
    minimum: float | None = None,
    exclusive_min: bool = False,
    maximum: float | None = None,
    exclusive_max: bool = False,
) -> None:
    if key not in table:
        return
    value = table[key]
    if integer:
        if not _is_int(value):
            errors.append(ConfigIssue("invalid_type", path, f"{path} must be an integer"))
            return
    elif not _is_number(value):
        errors.append(ConfigIssue("invalid_type", path, f"{path} must be a finite number"))
        return
    number = float(value)
    if not math.isfinite(number):
        errors.append(ConfigIssue("out_of_range", path, f"{path} must be finite"))
        return
    if minimum is not None and (number < minimum or (exclusive_min and number == minimum)):
        comparison = "greater than" if exclusive_min else "at least"
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must be {comparison} {minimum:g}",
            )
        )
        return
    if maximum is not None and (number > maximum or (exclusive_max and number == maximum)):
        comparison = "less than" if exclusive_max else "at most"
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must be {comparison} {maximum:g}",
            )
        )


def _check_species(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    species = document.get("species")
    if species is None:
        errors.append(
            ConfigIssue(
                "missing_section",
                "species",
                "a non-empty [[SPEC]] section is required",
                "define at least one species with LABEL and PSEUDO",
            )
        )
        return
    if not isinstance(species, list):
        errors.append(ConfigIssue("invalid_type", "species", "species must be an array of tables"))
        return
    if not species:
        errors.append(
            ConfigIssue(
                "missing_section",
                "species",
                "a non-empty [[SPEC]] section is required",
            )
        )
        return
    seen_labels: dict[str, int] = {}
    for index, entry in enumerate(species):
        path = f"species[{index}]"
        if not isinstance(entry, Mapping):
            errors.append(ConfigIssue("invalid_type", path, f"{path} must be a TOML table"))
            continue
        label = entry.get("label")
        if label is None:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    f"{path}.label",
                    "species label is required",
                    "set LABEL",
                )
            )
        elif not isinstance(label, str):
            errors.append(
                ConfigIssue("invalid_type", f"{path}.label", "species label must be a string")
            )
        elif not label:
            errors.append(ConfigIssue("empty", f"{path}.label", "species label must not be empty"))
        else:
            if label in seen_labels:
                errors.append(
                    ConfigIssue(
                        "duplicate_label",
                        f"{path}.label",
                        f"duplicate species label {label!r}",
                        "use a unique LABEL for every species",
                    )
                )
            else:
                seen_labels[label] = index
        if "pseudo" not in entry:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    f"{path}.pseudo",
                    "species pseudo is required",
                    "set PSEUDO",
                )
            )
        else:
            _check_string_field(entry, "pseudo", f"{path}.pseudo", errors, nonempty=True)
        _check_number_field(
            entry,
            "starting_magnetization",
            f"{path}.starting_magnetization",
            errors,
        )
        _check_number_field(entry, "angle1_deg", f"{path}.angle1_deg", errors)
        _check_number_field(entry, "angle2_deg", f"{path}.angle2_deg", errors)
        for key in ("d2_c6_ha_bohr6", "d2_vdw_radius_bohr"):
            _check_number_field(
                entry,
                key,
                f"{path}.{key}",
                errors,
                minimum=0.0,
                exclusive_min=True,
            )


def _check_control(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    control = _mapping_at(document, "control", errors)
    if control is None:
        return
    for key in ("structure", "pseudo_dir", "outdir", "prefix"):
        _check_string_field(control, key, f"control.{key}", errors)
    _check_number_field(
        control,
        "max_seconds",
        "control.max_seconds",
        errors,
        integer=True,
        minimum=0.0,
        exclusive_min=True,
    )


def _check_system(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    system = _mapping_at(document, "system", errors)
    if system is None:
        return
    for key in ("ecutwfc", "ecutrho", "degauss"):
        _check_number_field(system, key, f"system.{key}", errors, minimum=0.0)
    for key in ("tot_charge", "tot_magnetization"):
        _check_number_field(system, key, f"system.{key}", errors)
    if "nspin" in system:
        value = system["nspin"]
        if not _is_int(value):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    "system.nspin",
                    "system.nspin must be an integer",
                )
            )
        elif value not in (1, 2, 4):
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    "system.nspin",
                    "system.nspin must be 1, 2, or 4",
                )
            )
    _check_number_field(
        system,
        "nbnd",
        "system.nbnd",
        errors,
        integer=True,
        minimum=0.0,
    )
    for key in ("nr1", "nr2", "nr3"):
        _check_number_field(
            system,
            key,
            f"system.{key}",
            errors,
            integer=True,
            minimum=0.0,
            exclusive_min=True,
        )


def _check_numeric_sections(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    electrons = _mapping_at(document, "electrons", errors)
    if electrons is not None:
        _check_number_field(
            electrons,
            "electron_maxstep",
            "electrons.electron_maxstep",
            errors,
            integer=True,
            minimum=0.0,
            exclusive_min=True,
        )
        _check_number_field(
            electrons,
            "conv_thr",
            "electrons.conv_thr",
            errors,
            minimum=0.0,
            exclusive_min=True,
        )
        if "mixing_beta" in electrons:
            value = electrons["mixing_beta"]
            if not _is_number(value):
                errors.append(
                    ConfigIssue(
                        "invalid_type",
                        "electrons.mixing_beta",
                        "electrons.mixing_beta must be a finite number",
                    )
                )
            elif not math.isfinite(float(value)) or not (
                float(value) == -1.0 or 0.0 < float(value) <= 1.0
            ):
                errors.append(
                    ConfigIssue(
                        "out_of_range",
                        "electrons.mixing_beta",
                        "electrons.mixing_beta must be -1 or in (0, 1]",
                    )
                )
        _check_number_field(
            electrons,
            "diago_thr_init",
            "electrons.diago_thr_init",
            errors,
            minimum=0.0,
        )
        for key in ("diago_david_ndim", "mixing_ndim"):
            _check_number_field(
                electrons,
                key,
                f"electrons.{key}",
                errors,
                integer=True,
                minimum=0.0,
                exclusive_min=True,
            )
        _check_number_field(
            electrons,
            "extra_bands",
            "electrons.extra_bands",
            errors,
            integer=True,
            minimum=0.0,
        )

    ions = _mapping_at(document, "ions", errors)
    if ions is not None:
        _check_number_field(
            ions,
            "nstep",
            "ions.nstep",
            errors,
            integer=True,
            minimum=0.0,
        )
        for key in ("etot_conv_thr", "force_conv_thr"):
            _check_number_field(
                ions,
                key,
                f"ions.{key}",
                errors,
                minimum=0.0,
                exclusive_min=True,
            )

    cell = _mapping_at(document, "cell", errors)
    if cell is not None:
        _check_number_field(
            cell,
            "cell_conv_thr",
            "cell.cell_conv_thr",
            errors,
            minimum=0.0,
            exclusive_min=True,
        )
        _check_number_field(cell, "press", "cell.press", errors)

    optics = _mapping_at(document, "optics", errors)
    if optics is not None:
        for legacy in ("omega_max_ev", "broadening_ev"):
            if legacy in optics:
                errors.append(
                    ConfigIssue(
                        "invalid_input",
                        f"optics.{legacy}",
                        "legacy eV optics fields are not accepted; use Hartree values",
                        "use omega_max and broadening",
                    )
                )
        _check_number_field(
            optics,
            "omega_max",
            "optics.omega_max",
            errors,
            minimum=0.0,
            exclusive_min=True,
        )
        _check_number_field(
            optics,
            "npoints",
            "optics.npoints",
            errors,
            integer=True,
            minimum=2.0,
        )
        _check_number_field(
            optics,
            "broadening",
            "optics.broadening",
            errors,
            minimum=0.0,
            exclusive_min=True,
        )

    output = _mapping_at(document, "output", errors)
    if output is not None:
        _check_number_field(
            output,
            "dos_delta_e_ev",
            "output.dos_delta_e_ev",
            errors,
            minimum=0.0,
            exclusive_min=True,
        )
        for key in ("dos_emin_ev", "dos_emax_ev"):
            _check_number_field(output, key, f"output.{key}", errors)
        emin = output.get("dos_emin_ev")
        emax = output.get("dos_emax_ev")
        if (
            _is_number(emin)
            and _is_number(emax)
            and math.isfinite(float(emin))
            and math.isfinite(float(emax))
        ):
            if float(emax) <= float(emin):
                errors.append(
                    ConfigIssue(
                        "out_of_range",
                        "output.dos_emax_ev",
                        "output.dos_emax_ev must be greater than output.dos_emin_ev",
                    )
                )


def _check_kpoints(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    kpoints = _mapping_at(document, "kpoints", errors)
    if kpoints is None:
        return
    if "mode" not in kpoints:
        errors.append(
            ConfigIssue(
                "missing_key",
                "kpoints.mode",
                "kpoints.mode is required when [KPTS] is present",
            )
        )
        return
    mode = kpoints["mode"]
    if mode in _KPOINT_ALLOWED_FIELDS:
        allowed = _KPOINT_ALLOWED_FIELDS[mode]
        for key in kpoints:
            if key in _KNOWN_KPOINT_FIELDS and key not in allowed:
                errors.append(
                    ConfigIssue(
                        "inconsistent",
                        f"kpoints.{key}",
                        f"kpoints.{key} is not allowed for kpoints mode {mode!r}",
                    )
                )
    if mode == "gamma":
        return
    if mode == "automatic":
        if "grid" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.grid",
                    "kpoints.grid is required for automatic mode",
                )
            )
        else:
            _check_int_vector(
                kpoints["grid"],
                "kpoints.grid",
                errors,
                length=3,
                minimum=1,
            )
        if "shift" in kpoints:
            _check_shift(kpoints["shift"], "kpoints.shift", errors)
    elif mode == "spacing":
        if "spacing" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.spacing",
                    "kpoints.spacing is required for spacing mode",
                )
            )
        else:
            _check_number_field(
                kpoints,
                "spacing",
                "kpoints.spacing",
                errors,
                minimum=0.0,
                exclusive_min=True,
            )
        if "shift" in kpoints:
            _check_shift(kpoints["shift"], "kpoints.shift", errors)
    elif mode == "reduced":
        if "generators" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.generators",
                    "kpoints.generators is required for reduced mode",
                )
            )
        else:
            _check_generators(kpoints["generators"], errors)
        if "shift" in kpoints:
            _check_finite_vector(kpoints["shift"], "kpoints.shift", errors)
    elif mode == "explicit":
        if "points" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.points",
                    "kpoints.points is required for explicit mode",
                )
            )
        else:
            _check_explicit_points(kpoints["points"], errors)
    elif mode == "line":
        if "npoints" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.npoints",
                    "kpoints.npoints is required for line mode",
                )
            )
        else:
            _check_number_field(
                kpoints,
                "npoints",
                "kpoints.npoints",
                errors,
                integer=True,
                minimum=0.0,
                exclusive_min=True,
            )
        if "path" not in kpoints:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    "kpoints.path",
                    "kpoints.path is required for line mode",
                )
            )
        else:
            _check_line_path(kpoints["path"], errors)


def _check_int_vector(
    value: Any,
    path: str,
    errors: list[ConfigIssue],
    *,
    length: int,
    minimum: int,
) -> None:
    if not isinstance(value, list) or len(value) != length:
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must contain exactly {length} integers",
            )
        )
        return
    for index, item in enumerate(value):
        if not _is_int(item) or item < minimum:
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    f"{path}[{index}]",
                    f"{path}[{index}] must be an integer at least {minimum}",
                )
            )


def _check_shift(value: Any, path: str, errors: list[ConfigIssue]) -> None:
    if not isinstance(value, list) or len(value) != 3:
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must contain exactly three values",
            )
        )
        return
    for index, item in enumerate(value):
        if not _is_number(item) or float(item) not in (0.0, 1.0):
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    f"{path}[{index}]",
                    f"{path}[{index}] must be 0 or 1",
                )
            )


def _check_finite_vector(value: Any, path: str, errors: list[ConfigIssue]) -> None:
    if not isinstance(value, list) or len(value) != 3:
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must contain exactly three values",
            )
        )
        return
    for index, item in enumerate(value):
        if not _is_number(item) or not math.isfinite(float(item)):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    f"{path}[{index}]",
                    f"{path}[{index}] must be a finite number",
                )
            )


def _check_generators(value: Any, errors: list[ConfigIssue]) -> None:
    path = "kpoints.generators"
    if not isinstance(value, list) or len(value) != 3:
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must contain exactly three rows",
            )
        )
        return
    rows: list[list[float]] = []
    valid = True
    for row_index, row in enumerate(value):
        row_path = f"{path}[{row_index}]"
        if not isinstance(row, list) or len(row) != 3:
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    row_path,
                    f"{row_path} must contain exactly three numbers",
                )
            )
            valid = False
            continue
        if not all(_is_number(item) and math.isfinite(float(item)) for item in row):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    row_path,
                    f"{row_path} must contain finite numbers",
                )
            )
            valid = False
            continue
        rows.append([float(item) for item in row])
    if not valid or len(rows) != 3:
        return
    determinant = (
        rows[0][0] * (rows[1][1] * rows[2][2] - rows[1][2] * rows[2][1])
        - rows[0][1] * (rows[1][0] * rows[2][2] - rows[1][2] * rows[2][0])
        + rows[0][2] * (rows[1][0] * rows[2][1] - rows[1][1] * rows[2][0])
    )
    if abs(determinant) < 1e-12:
        errors.append(
            ConfigIssue(
                "out_of_range",
                path,
                f"{path} must form a non-singular 3x3 matrix",
            )
        )


def _check_explicit_points(value: Any, errors: list[ConfigIssue]) -> None:
    if not isinstance(value, list) or not value:
        errors.append(
            ConfigIssue(
                "out_of_range",
                "kpoints.points",
                "kpoints.points must be a non-empty array",
            )
        )
        return
    weights: list[float] = []
    for index, point in enumerate(value):
        path = f"kpoints.points[{index}]"
        if not isinstance(point, list) or len(point) != 4:
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    path,
                    f"{path} must contain four numbers",
                )
            )
            continue
        if not all(_is_number(item) and math.isfinite(float(item)) for item in point[:3]):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    path,
                    f"{path} coordinates must be finite numbers",
                )
            )
        weight = point[3]
        if not _is_number(weight) or not math.isfinite(float(weight)):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    f"{path}[3]",
                    f"{path}[3] must be a finite number",
                )
            )
        elif float(weight) <= 0.0:
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    f"{path}[3]",
                    f"{path}[3] must be positive",
                )
            )
        else:
            weights.append(float(weight))
    if len(weights) == len(value) and not math.isclose(
        sum(weights), 1.0, rel_tol=0.0, abs_tol=1e-9
    ):
        errors.append(
            ConfigIssue(
                "out_of_range",
                "kpoints.points",
                "kpoints.points weights must sum to 1",
            )
        )


def _check_line_path(value: Any, errors: list[ConfigIssue]) -> None:
    if not isinstance(value, list) or len(value) < 2:
        errors.append(
            ConfigIssue(
                "out_of_range",
                "kpoints.path",
                "kpoints.path must contain at least two nodes",
            )
        )
        return
    for index, node in enumerate(value):
        path = f"kpoints.path[{index}]"
        if not isinstance(node, list) or len(node) not in (3, 4):
            errors.append(
                ConfigIssue(
                    "out_of_range",
                    path,
                    f"{path} must contain three coordinates or a label and three coordinates",
                )
            )
            continue
        coordinates = node[1:] if len(node) == 4 else node
        if len(node) == 4 and not isinstance(node[0], str):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    f"{path}[0]",
                    f"{path}[0] must be a string label",
                )
            )
        if not all(_is_number(item) and math.isfinite(float(item)) for item in coordinates):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    path,
                    f"{path} coordinates must be finite numbers",
                )
            )


def _check_dftu(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    advanced = _mapping_at(document, "advanced", errors)
    if advanced is None:
        return
    dftu = _mapping_at(advanced, "dftu", errors, path="advanced.dftu")
    if dftu is None:
        return
    _check_string_field(dftu, "v_pairs", "advanced.dftu.v_pairs", errors)
    hubbard = dftu.get("hubbard")
    if hubbard is not None and not isinstance(hubbard, list):
        errors.append(
            ConfigIssue(
                "invalid_type",
                "advanced.dftu.hubbard",
                "advanced.dftu.hubbard must be an array of tables",
            )
        )
        hubbard = None
    if dftu.get("enable") is True and (not isinstance(hubbard, list) or not hubbard):
        errors.append(
            ConfigIssue(
                "missing_key",
                "advanced.dftu.hubbard",
                "advanced.dftu.enable = true requires a non-empty hubbard list",
            )
        )
    if not isinstance(hubbard, list):
        return
    for index, entry in enumerate(hubbard):
        path = f"advanced.dftu.hubbard[{index}]"
        if not isinstance(entry, Mapping):
            errors.append(ConfigIssue("invalid_type", path, f"{path} must be a TOML table"))
            continue
        has_species = "species" in entry
        has_atoms = "atoms" in entry
        if not has_species and not has_atoms:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    f"{path}.species",
                    "a Hubbard entry requires species or atoms",
                )
            )
        elif has_species and has_atoms:
            errors.append(
                ConfigIssue(
                    "inconsistent",
                    path,
                    "a Hubbard entry must set exactly one of species or atoms",
                )
            )
        if has_species:
            _check_string_field(
                entry,
                "species",
                f"{path}.species",
                errors,
                nonempty=True,
            )
        if has_atoms:
            atoms = entry["atoms"]
            if (
                not isinstance(atoms, list)
                or not atoms
                or not all(_is_int(item) and item >= 1 for item in atoms)
            ):
                errors.append(
                    ConfigIssue(
                        "out_of_range",
                        f"{path}.atoms",
                        f"{path}.atoms must be a non-empty array of positive integers",
                    )
                )
        shells = entry.get("shells")
        if shells is not None and (
            not isinstance(shells, list) or not all(isinstance(item, Mapping) for item in shells)
        ):
            errors.append(
                ConfigIssue(
                    "invalid_type",
                    f"{path}.shells",
                    f"{path}.shells must be an array of tables",
                )
            )
            shells = []
        if "orbital" in entry:
            _check_string_field(
                entry,
                "orbital",
                f"{path}.orbital",
                errors,
                nonempty=True,
            )
        elif shells is None:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    f"{path}.orbital",
                    "a Hubbard entry requires orbital when shells is absent",
                )
            )
        if "u" in entry:
            _check_number_field(entry, "u", f"{path}.u", errors, minimum=0.0)
        elif shells is None:
            errors.append(
                ConfigIssue(
                    "missing_key",
                    f"{path}.u",
                    "a Hubbard entry requires u when shells is absent",
                )
            )
        _check_number_field(entry, "j", f"{path}.j", errors, minimum=0.0)
        u = entry.get("u")
        j = entry.get("j")
        if _is_number(u) and _is_number(j) and math.isfinite(float(u)) and math.isfinite(float(j)):
            if float(j) > float(u):
                errors.append(
                    ConfigIssue(
                        "out_of_range",
                        f"{path}.j",
                        f"{path}.j must not be greater than u",
                    )
                )


def _check_spin_and_xc(document: Mapping[str, Any], errors: list[ConfigIssue]) -> None:
    system = document.get("system")
    if not isinstance(system, Mapping):
        return
    nspin_value = system.get("nspin")
    nspin: int | None
    if nspin_value is None:
        nspin = 1
    elif not _is_int(nspin_value) or nspin_value not in (1, 2, 4):
        nspin = None
    else:
        nspin = nspin_value
    noncolin = system.get("noncolin") is True
    if noncolin and nspin == 2:
        errors.append(
            ConfigIssue(
                "inconsistent",
                "system.noncolin",
                "system.noncolin = true cannot be combined with system.nspin = 2",
            )
        )
    if nspin is not None:
        effective_nspin = 4 if noncolin else nspin
        if system.get("lspinorb") is True and effective_nspin != 4:
            errors.append(
                ConfigIssue(
                    "inconsistent",
                    "system.lspinorb",
                    "system.lspinorb = true requires system.nspin = 4",
                )
            )
        species = document.get("species")
        if isinstance(species, list):
            for index, entry in enumerate(species):
                if not isinstance(entry, Mapping):
                    continue
                magnetization = entry.get("starting_magnetization")
                if (
                    _is_number(magnetization)
                    and math.isfinite(float(magnetization))
                    and float(magnetization) != 0.0
                    and effective_nspin not in (2, 4)
                ):
                    errors.append(
                        ConfigIssue(
                            "inconsistent",
                            f"species[{index}].starting_magnetization",
                            "non-zero starting_magnetization requires nspin 2 or 4",
                        )
                    )
                for key in ("angle1_deg", "angle2_deg"):
                    angle = entry.get(key)
                    if (
                        _is_number(angle)
                        and math.isfinite(float(angle))
                        and float(angle) != 0.0
                        and effective_nspin != 4
                    ):
                        errors.append(
                            ConfigIssue(
                                "inconsistent",
                                f"species[{index}].{key}",
                                f"non-zero {key} requires nspin 4",
                            )
                        )
    input_dft = system.get("input_dft")
    if input_dft in vocabulary.INPUT_DFT_LIBXC_ONLY and system.get("xc_backend") != "libxc":
        errors.append(
            ConfigIssue(
                "inconsistent",
                "system.input_dft",
                "scan/r2scan requires xc_backend = libxc",
            )
        )


def _check_task_consistency(
    document: Mapping[str, Any],
    errors: list[ConfigIssue],
    warnings: list[ConfigIssue],
) -> None:
    control = document.get("control")
    calculation = "scf"
    calculation_present = False
    if isinstance(control, Mapping):
        calculation_present = "calculation" in control
        value = control.get("calculation", "scf")
        if isinstance(value, str):
            calculation = value
    if calculation == "bands":
        kpoints = document.get("kpoints")
        if kpoints is None:
            errors.append(
                ConfigIssue(
                    "missing_section",
                    "kpoints",
                    f"calculation {calculation!r} requires a k-point section",
                )
            )
        elif isinstance(kpoints, Mapping):
            mode = kpoints.get("mode")
            if mode is not None and mode not in ("line", "explicit"):
                errors.append(
                    ConfigIssue(
                        "inconsistent",
                        "kpoints.mode",
                        f"calculation {calculation!r} requires kpoints mode line or explicit",
                    )
                )
    kpoints = document.get("kpoints")
    if isinstance(kpoints, Mapping) and kpoints.get("mode") == "line":
        pao = document.get("pao")
        pao_band_path = (
            (calculation == "pao" or not calculation_present)
            and isinstance(pao, Mapping)
            and pao.get("pao_bands") is True
        )
        if calculation not in ("bands", "nscf") and not pao_band_path:
            warnings.append(
                ConfigIssue(
                    "unsupported_kpoints",
                    "kpoints.mode",
                    "ARES line k-point mode requires bands, nscf, or a PAO band path",
                )
            )
    if calculation == "optics":
        output = document.get("output")
        if isinstance(output, Mapping) and output.get("save_eigen") is True:
            errors.append(
                ConfigIssue(
                    "inconsistent",
                    "output.save_eigen",
                    "optics configuration must not set save_eigen = true",
                )
            )
    if calculation == "md":
        warnings.append(
            ConfigIssue(
                "unsupported_task",
                "control.calculation",
                "current ARES rejects the md task",
            )
        )


def _render_toml(document: Mapping[str, Any]) -> str:
    root_scalars: dict[str, Any] = {}
    sections: list[str] = []
    for name, value in document.items():
        is_table = isinstance(value, Mapping)
        is_table_array = (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(item, Mapping) for item in value)
        )
        if is_table or is_table_array:
            sections.append(toml_render.dumps({name: value}).strip())
        else:
            root_scalars[name] = value
    parts: list[str] = []
    if root_scalars:
        parts.append(toml_render.dumps(root_scalars).strip())
    parts.extend(sections)
    return "\n\n".join(parts) + "\n"


def render_toml(document: Mapping[str, Any]) -> str:
    """Render an already-emitted ARES document to TOML text."""

    return _render_toml(document)


def render_commented_toml(document: Mapping[str, Any]) -> str:
    """Render an already-emitted ARES document with inline field comments."""

    return _render_commented_toml(document)


def _render_commented_toml(document: Mapping[str, Any]) -> str:
    text = _render_toml(document)
    lines: list[str] = []
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[[") and stripped.endswith("]]") and len(stripped) > 4:
            section = stripped[2:-2]
        elif stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1]
        else:
            match = _KEY_LINE.match(line)
            if match is not None:
                key = match.group(1)
                path = f"{section}.{key}" if section else key
                comment = _FIELD_COMMENTS.get(path)
                if comment is not None:
                    target = max(FIELD_COMMENT_COLUMN, len(line) + 1)
                    line = f"{line.ljust(target)}# {comment}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def _relative_path(target: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(target, base)).as_posix()
    except ValueError:
        return target.as_posix()


def _parse_species(items: Sequence[str], structure: Structure) -> dict[str, str]:
    if not items:
        return {label: f"{label}.upf" for label in structure.species_labels}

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
        f"{label}{count}"
        for label, count in zip(structure.species_labels, counts, strict=True)
        if count > 0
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
    _validate_xc_normalized(normalized)
    return normalized


def _validate_xc_normalized(normalized: Mapping[str, Any]) -> None:
    if (
        normalized.get("input_dft") in vocabulary.INPUT_DFT_LIBXC_ONLY
        and normalized.get("xc_backend") != "libxc"
    ):
        raise InputError(
            "scan/r2scan requires --xc-backend libxc",
            hint="use --xc-backend libxc for meta-GGA functionals",
        )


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


def _normalize_pao_options(options: Mapping[str, Any] | None) -> dict[str, Any]:
    if options is None:
        return {}
    if not isinstance(options, Mapping):
        raise InputError("PAO options must be a mapping")
    unknown = sorted(set(options) - _PAO_OPTION_KEYS)
    if unknown:
        raise InputError(
            "unknown PAO option(s): " + ", ".join(unknown),
        )
    result: dict[str, Any] = {}
    for key, value in options.items():
        if key in _PAO_BOOLEAN_KEYS:
            if not isinstance(value, bool):
                raise InputError(f"{key} must be true or false")
            result[key] = value
        elif key in {"pao_basis", "pao_shift", "pao_acbn0_restart"}:
            allowed = {
                "pao_basis": PAO_BASIS_OPTIONS,
                "pao_shift": PAO_SHIFT_OPTIONS,
                "pao_acbn0_restart": PAO_ACBN0_RESTART_OPTIONS,
            }[key]
            if value not in allowed:
                raise InputError(f"unsupported {key} value {value!r}")
            result[key] = value
        elif key == "pao_threshold":
            result[key] = _require_interval(value, key, 0.0, 1.0)
        elif key == "pao_nspinor":
            if isinstance(value, bool) or not isinstance(value, int) or value not in (1, 2):
                raise InputError("pao_nspinor must be 1 or 2")
            result[key] = value
        elif key in {
            "pao_acbn0_max_iter",
            "pao_eacbn0_max_iter",
        }:
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100:
                raise InputError(f"{key} must be an integer in 1..=100")
            result[key] = value
        elif key in {
            "pao_acbn0_tol",
            "pao_acbn0_mixing",
            "pao_eacbn0_tol",
            "pao_eacbn0_mixing",
        }:
            result[key] = _require_interval(value, key, 0.0, 1.0, exclusive_min=True)
        elif key in {"pao_eacbn0_v_cutoff", "pao_eacbn0_v_init"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise InputError(f"{key} must be a finite number")
            number = float(value)
            if not math.isfinite(number) or (key.endswith("cutoff") and number < 0.0):
                expected = "finite non-negative" if key.endswith("cutoff") else "finite"
                raise InputError(f"{key} must be a {expected} number")
            result[key] = number
        elif key in {"pao_eacbn0_pairs", "pao_acbn0_restart_dir"}:
            if not isinstance(value, (str, Path)) or not str(value):
                raise InputError(f"{key} must be a non-empty path or string")
            result[key] = str(value)
    return result


def _require_interval(
    value: Any,
    option: str,
    minimum: float,
    maximum: float,
    *,
    exclusive_min: bool = False,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{option} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise InputError(f"{option} must be finite")
    lower_ok = number > minimum if exclusive_min else number >= minimum
    if not lower_ok or number > maximum:
        boundary = f"({minimum}, {maximum}]" if exclusive_min else f"[{minimum}, {maximum}]"
        raise InputError(f"{option} must be in {boundary}")
    return number


def _rebase_pao_paths(options: Mapping[str, Any], output_dir: Path) -> dict[str, Any]:
    result = dict(options)
    pairs = result.get("pao_eacbn0_pairs")
    if isinstance(pairs, str):
        path = Path(pairs).resolve()
        _ensure_readable_file(path, "--pao-eacbn0-pairs")
        result["pao_eacbn0_pairs"] = _relative_path(path, output_dir)
    restart_dir = result.get("pao_acbn0_restart_dir")
    if isinstance(restart_dir, str):
        result["pao_acbn0_restart_dir"] = _relative_path(
            Path(restart_dir).resolve(),
            output_dir,
        )
    return result


def _validate_pao_dependencies(pao: dict[str, Any]) -> None:
    acbn0 = bool(pao.get("pao_acbn0", False))
    eacbn0 = bool(pao.get("pao_eacbn0", False))
    v_source = "pao_eacbn0_pairs" in pao or float(pao.get("pao_eacbn0_v_cutoff", 0.0)) > 0.0
    if eacbn0:
        if not acbn0:
            raise InputError(
                "pao_eacbn0 requires pao_acbn0=true",
                hint="enable ACBN0 U iteration before enabling joint eACBN0 U/V iteration",
            )
        if not v_source:
            raise InputError(
                "pao_eacbn0 requires pao_eacbn0_pairs or a positive pao_eacbn0_v_cutoff",
            )
    else:
        for key in ("pao_eacbn0_max_iter", "pao_eacbn0_tol", "pao_eacbn0_mixing"):
            if key in pao:
                raise InputError(f"{key} requires pao_eacbn0=true")
        if v_source and not pao.get("pao_hubbard_card", False):
            raise InputError(
                "a fixed V pair source requires pao_hubbard_card=true when eACBN0 is off",
            )
        if "pao_eacbn0_v_init" in pao and not v_source:
            raise InputError("pao_eacbn0_v_init requires a V pair source")
    if not acbn0:
        for key in ("pao_acbn0_max_iter", "pao_acbn0_tol", "pao_acbn0_mixing"):
            if key in pao:
                raise InputError(f"{key} requires pao_acbn0=true")
        if pao.get("pao_acbn0_restart", "off") != "off" or "pao_acbn0_restart_dir" in pao:
            raise InputError("pao_acbn0_restart requires pao_acbn0=true")
    restart = pao.get("pao_acbn0_restart", "off")
    if restart != "off":
        if "pao_acbn0_restart_dir" not in pao:
            raise InputError("pao_acbn0_restart requires pao_acbn0_restart_dir")
        if restart == "load":
            if int(pao.get("pao_acbn0_max_iter", 1)) != 1:
                raise InputError("pao_acbn0_restart=load requires pao_acbn0_max_iter=1")
            if eacbn0:
                if "pao_eacbn0_max_iter" not in pao:
                    pao["pao_eacbn0_max_iter"] = 1
                elif int(pao["pao_eacbn0_max_iter"]) != 1:
                    raise InputError("pao_acbn0_restart=load requires pao_eacbn0_max_iter=1")
    elif "pao_acbn0_restart_dir" in pao:
        raise InputError("pao_acbn0_restart_dir requires save or load restart mode")


def _finite_float(value: str, option: str) -> float:
    try:
        result = float(value)
    except ValueError as error:
        raise InputError(f"invalid {option} value {value!r}") from error
    if not math.isfinite(result):
        raise InputError(f"{option} value must be finite")
    return result


def _require_positive_finite(value: float, option: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{option} must be a finite positive number")
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise InputError(f"{option} must be a finite positive number")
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


def _ensure_table(document: dict[str, Any], key: str) -> dict[str, Any]:
    table = document.get(key)
    if table is None:
        table = {}
        document[key] = table
    if not isinstance(table, dict):
        raise InputError(f"expected [{key}] to be a TOML table")
    return table


def _source_calculation(document: Mapping[str, Any]) -> str:
    control = document.get("control")
    if not isinstance(control, Mapping):
        return "scf"
    value = control.get("calculation", "scf")
    if not isinstance(value, str):
        raise InputError("source calculation must be a canonical calculation name")
    return value


def _resolve_path_value(value: str, base: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = base / path
    return path.resolve()


def _document_input_paths(document: Mapping[str, Any], base: Path) -> list[Path]:
    paths: list[Path] = []
    control = document.get("control")
    if isinstance(control, Mapping):
        value = control.get("structure")
        if isinstance(value, str) and value:
            paths.append(_resolve_path_value(value, base))
        for key in ("read_restart", "read_rho", "read_wfc"):
            value = control.get(key)
            if isinstance(value, str) and value not in {"auto", "optional"}:
                paths.append(_resolve_path_value(value, base))
    advanced = document.get("advanced")
    if isinstance(advanced, Mapping):
        dftu = advanced.get("dftu")
        if isinstance(dftu, Mapping):
            value = dftu.get("v_pairs")
            if isinstance(value, str) and value:
                paths.append(_resolve_path_value(value, base))
    pao = document.get("pao")
    if isinstance(pao, Mapping):
        for key in pao_rules.PAO_PATH_KEYS:
            value = pao.get(key)
            if isinstance(value, str) and value:
                paths.append(_resolve_path_value(value, base))
    return paths


def _rebase_derived_source_paths(
    document: dict[str, Any],
    source_dir: Path,
    output_dir: Path,
) -> None:
    control = document.get("control")
    if isinstance(control, Mapping):
        for key in ("structure", "pseudo_dir"):
            value = control.get(key)
            if isinstance(value, str) and value:
                control[key] = _relative_path(
                    _resolve_path_value(value, source_dir),
                    output_dir,
                )
        for key in ("read_restart", "read_rho", "read_wfc"):
            value = control.get(key)
            if isinstance(value, str) and value not in {"auto", "optional"}:
                control[key] = _relative_path(
                    _resolve_path_value(value, source_dir),
                    output_dir,
                )
    advanced = document.get("advanced")
    if isinstance(advanced, Mapping):
        dftu = advanced.get("dftu")
        if isinstance(dftu, Mapping):
            value = dftu.get("v_pairs")
            if isinstance(value, str) and value:
                dftu["v_pairs"] = _relative_path(
                    _resolve_path_value(value, source_dir),
                    output_dir,
                )
    pao = document.get("pao")
    if isinstance(pao, Mapping):
        _rebase_pao_path_values(pao, source_dir, output_dir)


def _rebase_pao_path_values(
    pao: dict[str, Any],
    source_dir: Path,
    output_dir: Path,
) -> None:
    for key in pao_rules.PAO_PATH_KEYS:
        value = pao.get(key)
        if isinstance(value, str) and value:
            pao[key] = _relative_path(
                _resolve_path_value(value, source_dir),
                output_dir,
            )


def _species_entries(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InputError("source species must be an array of tables")
    entries: list[dict[str, Any]] = []
    for index, entry in enumerate(value):
        if not isinstance(entry, Mapping):
            raise InputError(f"source species entry {index} must be a table")
        entries.append(dict(entry))
    return entries


def _species_labels(entries: Sequence[Mapping[str, Any]], option: str) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get("label")
        if not isinstance(label, str) or not label:
            raise InputError(f"{option} species entry {index} has no valid label")
        if label in seen:
            raise InputError(f"duplicate species label {label!r} in {option}")
        seen.add(label)
        labels.append(label)
    return labels


def _replace_species(
    existing: Any,
    items: Sequence[str],
    structure: Structure,
) -> list[dict[str, Any]]:
    source_entries = _species_entries(existing)
    labels = _species_labels(source_entries, "the source")
    by_label = {label: entry for label, entry in zip(labels, source_entries, strict=True)}
    mapping = _parse_species(items, structure)
    entries: list[dict[str, Any]] = []
    for label in structure.species_labels:
        entry = copy.deepcopy(by_label.get(label, {}))
        entry["label"] = label
        entry["pseudo"] = mapping[label]
        entries.append(entry)
    return entries


def _validate_existing_species(value: Any, structure: Structure) -> None:
    entries = _species_entries(value)
    if not entries:
        raise InputError(
            "the source configuration has no species mapping for the target structure",
            hint="pass --species LABEL:PSEUDO for every target species",
        )
    labels = set(_species_labels(entries, "the source"))
    expected = set(structure.species_labels)
    missing = sorted(expected - labels)
    extra = sorted(labels - expected)
    if missing or extra:
        details: list[str] = []
        if missing:
            details.append("missing: " + ", ".join(repr(label) for label in missing))
        if extra:
            details.append("extra: " + ", ".join(repr(label) for label in extra))
        raise InputError(
            "the source species mapping does not match the target structure ("
            + "; ".join(details)
            + ")",
            hint="pass --species LABEL:PSEUDO for every target species",
        )


def _apply_xc_overrides(
    system: dict[str, Any],
    input_dft: str | None,
    xc_backend: str | None,
) -> None:
    fields: dict[str, Any] = {}
    if input_dft is not None:
        fields["input_dft"] = _parse_input_dft(input_dft)
    elif "input_dft" in system:
        fields["input_dft"] = system["input_dft"]
    backend = xc_backend if xc_backend is not None else system.get("xc_backend")
    if xc_backend is not None and xc_backend not in INIT_XC_BACKENDS:
        raise InputError(
            f"unsupported XC backend {xc_backend!r}",
            hint="use --xc-backend builtin or --xc-backend libxc",
        )
    if backend is not None:
        if not isinstance(backend, str) or backend not in INIT_XC_BACKENDS:
            raise InputError(f"unsupported XC backend {backend!r}")
        fields["xc_backend"] = vocabulary.enum_code("system.xc_backend", backend)
    if not fields:
        return
    normalized = vocabulary.normalize_document({"system": fields})["system"]
    _validate_xc_normalized(normalized)
    for key in ("input_dft", "xc_backend"):
        if key in normalized:
            system[key] = normalized[key]


def _reject_legacy_optics(optics: Mapping[str, Any], origin: str) -> None:
    legacy = [key for key in ("omega_max_ev", "broadening_ev") if key in optics]
    if legacy:
        raise InputError(
            f"{origin} contains legacy eV optics field(s): {', '.join(legacy)}",
            hint="use omega_max and broadening in Hartree",
        )


def _load_fragment(
    path: str | Path,
    scope: str,
    option: str,
) -> dict[str, Any]:
    source = Path(path)
    if scope == "kpoints" and not source.is_file():
        modes = ", ".join(word for _code, word in vocabulary.ENUM_TABLES["kpoints.mode"])
        raise FileIOError(
            f"cannot read k-points fragment {source}",
            hint=(
                "pass --kpoints MODE directly with its options, or provide a [KPTS] "
                f"TOML file; valid k-point modes: {modes}"
            ),
        )
    document = load(path)
    upper = vocabulary.uppercase_name("", scope)
    if set(document) != {scope}:
        raise InputError(
            f"{option} must contain exactly one [{upper}] section",
            hint=f"provide a TOML file whose only top-level section is [{upper}]",
        )
    fragment = document[scope]
    if not isinstance(fragment, Mapping) or not fragment:
        raise InputError(f"{option} fragment must not be empty")
    return dict(fragment)


def _guard_derived_output(
    output: Path,
    source_file: Path,
    source_input_paths: Sequence[Path],
    target_input_paths: Sequence[Path],
    fragment_paths: Sequence[Path],
) -> None:
    inputs = [source_file, *source_input_paths, *target_input_paths, *fragment_paths]
    for path in inputs:
        if output == path:
            raise FileIOError(
                "refusing to overwrite an input file",
                hint="choose a different --output path",
            )


def _invalid_toml(source: Path, error: toml.TomlDecodeError) -> InputError:
    return InputError(
        f"invalid TOML in configuration file {source}: {error}",
        hint="check the TOML syntax around the reported position",
    )
