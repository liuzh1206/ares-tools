"""Interactive numbered menu; the menu only builds CLI argv and calls main()."""

from __future__ import annotations

import io
import math
import os
import re
import shlex
import shutil
import sys
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from contextlib import redirect_stderr
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path

from ares_tools.ares import vocabulary
from ares_tools.ares.artifacts import detect_data_prefix
from ares_tools.ares.config import (
    INIT_CELL_DOFREE,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
    NSCF_TASKS,
    OPTICS_BROADENING_DEFAULT,
    OPTICS_NPOINTS_DEFAULT,
    OPTICS_OMEGA_MAX_DEFAULT,
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
)
from ares_tools.ares.config import load as load_config
from ares_tools.ares.epc import (
    EPC_CALC_RUNS,
    EPC_CALC_TYPES,
    EPC_METHODS,
    default_epc_method,
    default_epc_output,
)
from ares_tools.ares.kpoints import KPOINT_MODES, parse_generators, parse_manual_path
from ares_tools.ares.pao import PAO_PROPERTY_DEFAULTS, PAO_PROPERTY_FLAGS
from ares_tools.ares.structure_edit import parse_atom_selection, parse_axes
from ares_tools.ares.structures import read_structure
from ares_tools.core.errors import EXIT_OK, AresToolsError, InputError
from ares_tools.results.epc import EPC_KIND_ARTIFACTS, EPC_PLOT_KINDS
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.pao import PAO_KIND_ARTIFACTS, PAO_PLOT_KINDS

_COLOR_RESET = "\033[0m"
_COLOR_COMMAND = "36"
_COLOR_ERROR = "31"
_COLOR_WARNING = "33"
_COLOR_SUCCESS = "32"
_COLOR_NOTE = "36"
_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def _display_width(text: str) -> int:
    """Return the terminal column width of one uncolored or colored string."""
    visible = _ANSI_ESCAPE.sub("", text)
    width = 0
    for character in visible:
        if unicodedata.combining(character):
            continue
        width += 2 if unicodedata.east_asian_width(character) in "WF" else 1
    return width


def _terminal_columns() -> int:
    return max(1, shutil.get_terminal_size(fallback=(80, 24)).columns)


def _line_rows(text: str) -> int:
    """Return how many terminal rows one printed line occupies."""
    columns = _terminal_columns()
    return max(1, (_display_width(text) + columns - 1) // columns)


def _take_display_prefix(text: str, width: int) -> tuple[str, str]:
    taken: list[str] = []
    used = 0
    for index, character in enumerate(text):
        character_width = (
            0
            if unicodedata.combining(character)
            else 2
            if unicodedata.east_asian_width(character) in "WF"
            else 1
        )
        if taken and used + character_width > width:
            return "".join(taken), text[index:]
        taken.append(character)
        used += character_width
        if used >= width:
            return "".join(taken), text[index + 1 :]
    return "".join(taken), ""


def _wrap_text(text: str, width: int) -> list[str]:
    if not text:
        return [""]
    lines: list[str] = []
    current = ""
    for word in text.split():
        while _display_width(word) > width:
            prefix, word = _take_display_prefix(word, width)
            if current:
                lines.append(current)
                current = ""
            if prefix:
                lines.append(prefix)
        if not word:
            continue
        candidate = f"{current} {word}" if current else word
        if _display_width(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def _wrapped_prefixed(prefix: str, text: str, *, enabled: bool = True) -> list[str]:
    if not enabled:
        return [f"{prefix}{text}"]
    width = _terminal_columns()
    prefix_width = _display_width(prefix)
    available = max(1, width - prefix_width)
    chunks: list[str] = []
    for paragraph in text.splitlines() or [""]:
        chunks.extend(_wrap_text(paragraph, available))
    if not chunks:
        chunks = [""]
    indent = " " * prefix_width
    return [prefix + chunks[0], *(indent + chunk for chunk in chunks[1:])]


def _color_enabled(stream: object) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("CLICOLOR") == "0":
        return False
    if os.environ.get("TERM", "").lower() == "dumb":
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def _color_line(line: str, code: str, stream: object) -> str:
    if not _color_enabled(stream):
        return line
    return f"\033[{code}m{line}{_COLOR_RESET}"


def _print_error(message: str) -> None:
    lines = message.splitlines() or [""]
    for line in lines:
        print(_color_line(f"!!! ERROR {line}", _COLOR_ERROR, sys.stderr), file=sys.stderr)


class _MenuQuit(Exception):
    """Leave the menu completely."""


@dataclass
class KPointDraft:
    """Remember the k-point choices made in the configuration-init workflow."""

    mode: str | None = None
    grid: str | None = None
    shift: str | None = None
    spacing: str | None = None
    generators: str | None = None
    points: str | None = None
    path: str | None = None
    path_file: str | None = None
    npoints: str | None = None
    auto_path: bool = False
    pbc: str | None = None

    def reset(self, mode: str) -> None:
        self.mode = mode
        self.grid = None
        self.shift = None
        self.spacing = None
        self.generators = None
        self.points = None
        self.path = None
        self.path_file = None
        self.npoints = None
        self.auto_path = False
        self.pbc = None

    def argv(self) -> list[str]:
        if self.mode is None:
            raise ValueError("k-point mode is not set")
        argv = ["--kpoints", self.mode]
        if self.grid:
            argv += ["--grid", *self.grid.split()]
        if self.shift:
            argv += ["--shift", *self.shift.split()]
        if self.spacing:
            argv += ["--spacing", self.spacing]
        if self.generators:
            argv += ["--generators", self.generators]
        if self.points:
            argv += ["--points", self.points]
        if self.path:
            argv += ["--path", self.path]
        if self.path_file:
            argv += ["--path-file", self.path_file]
        if self.npoints:
            argv += ["--npoints", self.npoints]
        if self.auto_path:
            argv.append("--auto-path")
        if self.pbc:
            argv += ["--pbc", *self.pbc.split()]
        return argv

    def summary(self) -> str:
        if self.mode is None:
            return "<not set>"
        parts = [self.mode]
        if self.grid:
            parts.append(f"grid={self.grid}")
        if self.spacing:
            parts.append(f"spacing={self.spacing}")
        if self.generators:
            parts.append("generators=set")
        if self.points:
            parts.append(f"points={self.points}")
        if self.path:
            parts.append("path=text")
        if self.path_file:
            parts.append(f"path-file={self.path_file}")
        if self.auto_path:
            parts.append("auto-path")
        if self.npoints:
            parts.append(f"npoints={self.npoints}")
        if self.shift:
            parts.append(f"shift={self.shift}")
        if self.pbc:
            parts.append(f"pbc={self.pbc} ({_pbc_summary(self.pbc)})")
        return " ".join(parts)


def _pbc_summary(value: str) -> str:
    parts = value.split()
    if len(parts) != 3:
        return value
    periodic = [axis for axis, flag in zip("abc", parts, strict=True) if flag == "1"]
    isolated = [axis for axis, flag in zip("abc", parts, strict=True) if flag == "0"]
    if not isolated:
        return "a, b, c periodic"
    if not periodic:
        return "a, b, c isolated"
    return f"{', '.join(periodic)} periodic; {', '.join(isolated)} isolated"


@dataclass
class ConfigInitDraft:
    """Mutable settings for one config-init workflow."""

    task: str = "scf"
    structure: str | None = None
    outdir: str | None = None
    kpoints: KPointDraft = field(default_factory=KPointDraft)
    nspin: str | None = None
    lspinorb: bool = False
    starting_magnetization: list[str] = field(default_factory=list)
    spin_angle: list[str] = field(default_factory=list)
    input_dft: str | None = None
    xc_backend: str | None = None
    vdw_correction: str | None = None
    hubbard: list[str] = field(default_factory=list)
    hubbard_atom: list[str] = field(default_factory=list)
    dftu_formulation: str | None = None
    dftu_projector: str | None = None
    v_pairs: str | None = None
    ecut: str | None = None
    erho: str | None = None
    fft_grid: str | None = None
    cell_dofree: str = "all"
    species: list[str] = field(default_factory=list)
    pseudo_dir: str = "."
    prefix: str | None = None
    output: str | None = None
    force: bool = False

    def resolved_output(self) -> str:
        return self.output or f"{self.task}.toml"

    def advanced_summary(self) -> str:
        parts: list[str] = []
        if self.nspin:
            parts.append(f"nspin={self.nspin}")
        if self.lspinorb:
            parts.append("lspinorb")
        if self.input_dft:
            parts.append(f"dft={self.input_dft}")
        if self.xc_backend:
            parts.append(f"xc={self.xc_backend}")
        if self.vdw_correction:
            parts.append(f"vdw={self.vdw_correction}")
        if self.hubbard:
            parts.append("hubbard=set")
        if self.hubbard_atom:
            parts.append("hubbard-atom=set")
        if self.ecut:
            parts.append(f"ecut={self.ecut}")
        if self.prefix:
            parts.append(f"prefix={self.prefix}")
        if self.task == "vc-relax":
            parts.append(f"cell={self.cell_dofree}")
        return ", ".join(parts) or "-"

    def to_argv(self) -> list[str]:
        argv = ["config", "init", "--task", self.task]
        if self.structure:
            argv += ["--structure", self.structure]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        argv += self.kpoints.argv()
        for entry in self.species:
            argv += ["--species", entry]
        if self.pseudo_dir != ".":
            argv += ["--pseudo-dir", self.pseudo_dir]
        if self.nspin:
            argv += ["--nspin", self.nspin]
        if self.lspinorb:
            argv.append("--lspinorb")
        for entry in self.starting_magnetization:
            argv += ["--starting-magnetization", entry]
        for entry in self.spin_angle:
            argv += ["--spin-angle", entry]
        if self.input_dft:
            argv += ["--input-dft", self.input_dft]
        if self.xc_backend:
            argv += ["--xc-backend", self.xc_backend]
        if self.vdw_correction and self.vdw_correction != "none":
            argv += ["--vdw-correction", self.vdw_correction]
        for entry in self.hubbard:
            argv += ["--hubbard", entry]
        for entry in self.hubbard_atom:
            argv += ["--hubbard-atom", entry]
        if self.dftu_formulation:
            argv += ["--dftu-formulation", self.dftu_formulation]
        if self.dftu_projector:
            argv += ["--dftu-projector", self.dftu_projector]
        if self.v_pairs:
            argv += ["--v-pairs", self.v_pairs]
        if self.ecut:
            argv += ["--ecut", self.ecut]
        if self.erho:
            argv += ["--erho", self.erho]
        if self.fft_grid:
            argv += ["--fft-grid", *self.fft_grid.split()]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.task == "vc-relax":
            argv += ["--cell-dofree", self.cell_dofree]
        argv += ["-o", self.resolved_output()]
        if self.force:
            argv.append("--force")
        return argv


@dataclass
class SupercellDraft:
    """Settings for one supercell menu form."""

    repeat: str = "1 1 1"
    output: str = "supercell.cell"
    force: bool = False


@dataclass
class FixAtomsDraft:
    """Settings for one fix-atoms menu form."""

    atoms: str = ""
    axes: str = "xyz"
    output: str = "fix.cell"
    force: bool = False


@dataclass
class VacuumDraft:
    """Settings for one vacuum-layer menu form."""

    thickness: str = "15.0"
    axis: str = "c"
    output: str = "vacuum.cell"
    force: bool = False


@dataclass
class CenterDraft:
    """Settings for one center-along-z menu form."""

    output: str = "center.cell"
    force: bool = False


@dataclass
class PaoDraft:
    """Persistent PAO projection and ACBN0 settings for the derive form."""

    basis: str = "auto"
    threshold: str = "0.95"
    shift: str = "overlap"
    nspinor: str = "1"
    interp: bool = True
    acbn0: bool = False
    acbn0_max_iter: str = "1"
    acbn0_restart: str = "off"
    acbn0_restart_dir: str | None = None
    eacbn0: bool = False
    eacbn0_max_iter: str = "50"
    eacbn0_v_cutoff: str = "2.6"
    eacbn0_pairs: str | None = None
    hubbard_card: bool = False

    def projection_argv(self) -> list[str]:
        args = [
            "--pao-basis",
            self.basis,
            "--pao-threshold",
            self.threshold,
            "--pao-shift",
            self.shift,
            "--pao-nspinor",
            self.nspinor,
        ]
        if self.interp:
            args.append("--pao-interp")
        return args

    def argv(self) -> list[str]:
        args = self.projection_argv()
        if not self.acbn0:
            return args
        args += ["--pao-acbn0", "--pao-acbn0-max-iter", self.acbn0_max_iter]
        if self.acbn0_restart != "off":
            args += [
                "--pao-acbn0-restart",
                self.acbn0_restart,
                "--pao-acbn0-restart-dir",
                self.acbn0_restart_dir or "",
            ]
        if self.eacbn0:
            args += [
                "--pao-eacbn0",
                "--pao-eacbn0-max-iter",
                self.eacbn0_max_iter,
                "--pao-eacbn0-v-cutoff",
                self.eacbn0_v_cutoff,
            ]
            if self.eacbn0_pairs:
                args += ["--pao-eacbn0-pairs", self.eacbn0_pairs]
        if self.hubbard_card:
            args.append("--pao-hubbard-card")
        return args

    def summary(self) -> str:
        parts = [
            f"basis={self.basis}",
            f"threshold={self.threshold}",
            f"shift={self.shift}",
            f"nspinor={self.nspinor}",
            f"interp={'yes' if self.interp else 'no'}",
        ]
        if not self.acbn0:
            parts.append("acbn0=no")
            return ", ".join(parts)
        parts.append(f"acbn0=yes, max_iter={self.acbn0_max_iter}")
        parts.append(f"restart={self.acbn0_restart}")
        if self.acbn0_restart != "off":
            parts.append(f"restart_dir={self.acbn0_restart_dir or '-'}")
        parts.append(f"eacbn0={'yes' if self.eacbn0 else 'no'}")
        if self.eacbn0:
            parts.append(f"eacbn0_max_iter={self.eacbn0_max_iter}")
            parts.append(f"v_cutoff={self.eacbn0_v_cutoff}")
            if self.eacbn0_pairs:
                parts.append(f"pairs={self.eacbn0_pairs}")
        parts.append(f"hubbard={'yes' if self.hubbard_card else 'no'}")
        return ", ".join(parts)


_PAO_PROPERTY_NAME_BY_FIELD = {
    field: flag.removeprefix("--pao-").replace("-", "_") for field, flag in PAO_PROPERTY_FLAGS
}


def _parse_pao_task_numbers(value: str) -> tuple[int, ...]:
    numbers: set[int] = set()
    for raw in value.replace(",", " ").split():
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", raw)
        if match is None:
            raise ValueError(f"invalid task number or range {raw!r}")
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end > len(PAO_PROPERTY_FLAGS) or start > end:
            raise ValueError(
                f"task numbers must be in 1..{len(PAO_PROPERTY_FLAGS)} and ranges must ascend"
            )
        numbers.update(range(start, end + 1))
    return tuple(sorted(numbers))


def _validate_pao_task_numbers(value: str) -> str:
    numbers = _parse_pao_task_numbers(value)
    if not numbers:
        raise ValueError("choose at least one ares-pao property task")
    return " ".join(str(number) for number in numbers)


@dataclass
class PaoPropertyDraft:
    """Persistent source/property/output settings for the ares-pao form."""

    source: str | None = None
    tasks: set[str] = field(default_factory=set)
    parameters: dict[str, str] = field(default_factory=dict)
    output: str = "pao_properties.toml"
    force: bool = False

    def argv(self) -> list[str]:
        argv = ["pao", "properties", "--from", self.source or "", "-o", self.output]
        for field_name, flag in PAO_PROPERTY_FLAGS:
            if field_name in self.tasks:
                argv.append(flag)
        argv += _pao_parameter_argv(self.parameters)
        if self.force:
            argv.append("--force")
        return argv

    def parameter_summary(self) -> str:
        if not self.parameters:
            return "ARES defaults"
        return f"{len(self.parameters)} override(s) + ARES defaults"

    def header_lines(self) -> list[str]:
        enabled = [
            _PAO_PROPERTY_NAME_BY_FIELD[field_name]
            for field_name, _flag in PAO_PROPERTY_FLAGS
            if field_name in self.tasks
        ]
        return [
            "PAO properties input (ares-pao)",
            "Current settings:",
            _summary_line(
                f"  Source    = {self.source or 'not set (required)'}",
                required=not self.source,
                keys=("Source PAO projection input",),
            ),
            _summary_line(
                f"  Tasks     = {', '.join(enabled) or '(none)'}",
                required=not self.tasks,
                keys=("ares-pao property tasks",),
            ),
            _summary_line(
                f"  Parameters = {self.parameter_summary()}",
                keys=("Function parameters",),
            ),
            _summary_line(f"  Output    = {self.output}", keys=("Output config",)),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]


@dataclass
class PaoModelDraft:
    """Persistent source/PAO/output settings for projection and U/V stages."""

    source: str | None = None
    pao: PaoDraft = field(default_factory=PaoDraft)
    output: str = ""
    nbnd: str | None = None
    force: bool = False

    @staticmethod
    def default_output(intent: str) -> str:
        return "pao_projection.toml" if intent == "projection" else "pao_uv.toml"

    def output_path(self, intent: str) -> str:
        return self.output or self.default_output(intent)

    def argv(self, intent: str) -> list[str]:
        argv = ["pao", intent, "--from", self.source or "", "-o", self.output_path(intent)]
        if self.nbnd:
            argv += ["--nbnd", self.nbnd]
        if intent == "projection":
            argv += self.pao.projection_argv()
        else:
            argv += self.pao.argv()
        if self.force:
            argv.append("--force")
        return argv

    def header_lines(self, intent: str) -> list[str]:
        title = "PAO projection input" if intent == "projection" else "PAO U/V solve input"
        return [
            title,
            "Current settings:",
            _summary_line(
                f"  Source SCF = {self.source or 'not set (required)'}",
                required=not self.source,
                keys=("Source SCF input",),
            ),
            _summary_line(
                f"  PAO        = {self.pao.summary()}",
                keys=("PAO projection settings", "PAO U/V settings"),
            ),
            _summary_line(f"  Output     = {self.output_path(intent)}", keys=("Output config",)),
            _summary_line(f"  NBND       = {self.nbnd or '-'}", keys=("NBND",)),
            _summary_line(
                f"  Overwrite  = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]


@dataclass
class OpticsDraft:
    """Persistent direct/fragment optics settings for the derive form."""

    mode: str = "direct"
    fragment: str | None = None
    omega_max: str = str(OPTICS_OMEGA_MAX_DEFAULT)
    npoints: str = str(OPTICS_NPOINTS_DEFAULT)
    broadening: str = str(OPTICS_BROADENING_DEFAULT)

    def argv(self) -> list[str]:
        if self.mode == "fragment":
            return ["--optics-file", self.fragment or ""]
        return [
            "--optics-omega-max",
            self.omega_max,
            "--optics-npoints",
            self.npoints,
            "--optics-broadening",
            self.broadening,
        ]

    def summary(self) -> str:
        if self.mode == "fragment":
            return f"fragment={self.fragment or '-'}"
        return (
            f"direct, omega_max={self.omega_max}, npoints={self.npoints}, "
            f"broadening={self.broadening}"
        )


@dataclass
class NscfDraft:
    """Persistent settings for the fixed-potential input form."""

    task: str = "nscf"
    source: str | None = None
    kpoints: KPointDraft = field(default_factory=KPointDraft)
    output: str | None = None
    nbnd: str | None = None
    attach_pao: bool = False
    pao: PaoDraft = field(default_factory=PaoDraft)
    optics: OpticsDraft = field(default_factory=OpticsDraft)
    force: bool = False
    kpoints_warning: bool = False

    def argv(self) -> list[str]:
        argv = ["nscf", "--task", self.task]
        if self.source:
            argv += ["--from", self.source]
        if self.kpoints.mode is not None:
            argv += self.kpoints.argv()
        if self.output:
            argv += ["-o", self.output]
        if self.nbnd:
            argv += ["--nbnd", self.nbnd]
        if self.task == "nscf" and self.attach_pao:
            argv += ["--attach-pao", *self.pao.argv()]
        if self.task == "optics":
            argv += self.optics.argv()
        if self.force:
            argv.append("--force")
        return argv

    def header_lines(self) -> list[str]:
        kpoints_display = (
            "not set (required)"
            if self.task in {"nscf", "bands"} and self.kpoints.mode is None
            else self.kpoints.summary()
            if self.kpoints.mode is not None
            else "-"
        )
        output_display = self.output or f"{self.task}.toml (default)"
        lines = [
            "Fixed-potential input (NSCF/bands/DOS/PDOS/optics)",
            "Current settings:",
            _summary_line(f"  Calculation = {self.task}", keys=("Calculation",)),
            _summary_line(
                f"  Source SCF  = {self.source or 'not set (required)'}",
                required=not self.source,
                keys=("Source SCF input",),
            ),
            _summary_line(
                f"  K-points    = {kpoints_display}",
                required=self.task in {"nscf", "bands"} and self.kpoints.mode is None,
                warning=self.kpoints_warning,
                keys=("K-points",),
            ),
            _summary_line(f"  Output      = {output_display}", keys=("Output config",)),
            _summary_line(f"  NBND        = {self.nbnd or '-'}", keys=("NBND",)),
            _summary_line(
                f"  Overwrite   = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]
        if self.task == "nscf":
            lines.append(
                _summary_line(
                    f"  Attach PAO  = {'yes' if self.attach_pao else 'no'}",
                    keys=("Attach PAO block",),
                )
            )
            if self.attach_pao:
                lines.append(
                    _summary_line(f"  PAO         = {self.pao.summary()}", keys=("PAO settings",))
                )
        if self.task == "optics":
            lines.append(
                _summary_line(f"  Optics      = {self.optics.summary()}", keys=("Optics settings",))
            )
        return lines


@dataclass
class InspectDraft:
    """Persistent settings for the run-inspection menu form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    json_output: bool = False

    def argv(self) -> list[str]:
        argv = ["inspect", "--dir", self.directory]
        if self.config:
            argv += ["--config", self.config]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        if self.json_output:
            argv.append("--json")
        return argv

    def header_lines(self) -> list[str]:
        return [
            "Run inspection",
            "Current settings:",
            _summary_line(f"  Directory = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(f"  Prefix    = {self.prefix or '-'}", keys=("Prefix override",)),
            _summary_line(f"  Outdir    = {self.outdir or '-'}", keys=("Outdir override",)),
            _summary_line(
                f"  JSON      = {'yes' if self.json_output else 'no'}",
                keys=("JSON output",),
            ),
        ]


def _default_dat_output(output_format: str) -> str:
    return "default .dat" if output_format == "dat" else "stdout"


@dataclass
class BandsExtractDraft:
    """Persistent settings for the bands-extraction menu form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    source_file: str | None = None
    spin: str = "all"
    output_format: str = "csv"
    wide: bool = False
    relative_to_fermi: bool = False
    output: str | None = None
    force: bool = False
    prefix_ambiguous: bool = False

    def argv(self) -> list[str]:
        argv = ["bands", "extract", "--dir", self.directory]
        if self.config:
            argv += ["--config", self.config]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        if self.source_file:
            argv += ["--file", self.source_file]
        argv += ["--spin", self.spin, "--format", self.output_format]
        if self.wide:
            argv.append("--wide")
        if self.relative_to_fermi:
            argv.append("--relative-to-fermi")
        if self.output:
            argv += ["-o", self.output]
            if self.force:
                argv.append("--force")
        return argv

    def header_lines(self) -> list[str]:
        return [
            "Bands extraction",
            "Current settings:",
            _summary_line(f"  Directory = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix    = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(f"  Outdir    = {self.outdir or '-'}", keys=("Outdir override",)),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("Eigen/bands file",)),
            _summary_line(f"  Spin      = {self.spin}", keys=("Spin",)),
            _summary_line(f"  Format    = {self.output_format}", keys=("Format",)),
            _summary_line(
                f"  Wide      = {'yes' if self.wide else 'no'}",
                keys=("Wide output",),
            ),
            _summary_line(
                f"  Fermi     = {'relative' if self.relative_to_fermi else 'absolute'}",
                keys=("Relative to Fermi",),
            ),
            _summary_line(
                f"  Output    = {self.output or _default_dat_output(self.output_format)}",
                keys=("Output file",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]


@dataclass
class BandsPlotDraft:
    """Persistent settings for the bands-plot menu form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    source_file: str | None = None
    output: str | None = None
    force: bool = False
    show: bool = False
    prefix_ambiguous: bool = False

    def argv(self) -> list[str]:
        argv = ["bands", "plot", "--dir", self.directory]
        if self.config:
            argv += ["--config", self.config]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        if self.source_file:
            argv += ["--file", self.source_file]
        if self.output:
            argv += ["-o", self.output]
            if self.force:
                argv.append("--force")
        if self.show:
            argv.append("--show")
        return argv

    def header_lines(self) -> list[str]:
        return [
            "Bands plot",
            "Current settings:",
            _summary_line(f"  Directory = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix    = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(f"  Outdir    = {self.outdir or '-'}", keys=("Outdir override",)),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("Eigen/bands file",)),
            _summary_line(
                f"  Output    = {self.output or 'bands.png (default)'}",
                keys=("Output image",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
            _summary_line(
                f"  Show      = {'yes' if self.show else 'no'}",
                keys=("Show figure",),
            ),
        ]


@dataclass
class DosExtractDraft:
    """Persistent settings for a DOS or PDOS extraction form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    source_file: str | None = None
    spin: str = "all"
    output_format: str = "csv"
    wide: bool = False
    relative_to_fermi: bool = False
    output: str | None = None
    force: bool = False
    prefix_ambiguous: bool = False

    def argv(self, kind: str) -> list[str]:
        argv = ["dos", "extract", "--dir", self.directory, "--kind", kind]
        if self.config:
            argv += ["--config", self.config]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        if self.source_file:
            argv += ["--file", self.source_file]
        argv += ["--spin", self.spin, "--format", self.output_format]
        if self.wide:
            argv.append("--wide")
        if self.relative_to_fermi:
            argv.append("--relative-to-fermi")
        if self.output:
            argv += ["-o", self.output]
            if self.force:
                argv.append("--force")
        return argv

    def header_lines(self, kind: str) -> list[str]:
        return [
            "DOS extraction",
            "Current settings:",
            f"  Kind      = {kind}",
            _summary_line(f"  Directory = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix    = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(f"  Outdir    = {self.outdir or '-'}", keys=("Outdir override",)),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("DOS/PDOS file",)),
            _summary_line(f"  Spin      = {self.spin}", keys=("Spin",)),
            _summary_line(f"  Format    = {self.output_format}", keys=("Format",)),
            _summary_line(
                f"  Wide      = {'yes' if self.wide else 'no'}",
                keys=("Wide output",),
            ),
            _summary_line(
                f"  Fermi     = {'relative' if self.relative_to_fermi else 'absolute'}",
                keys=("Relative to Fermi",),
            ),
            _summary_line(
                f"  Output    = {self.output or _default_dat_output(self.output_format)}",
                keys=("Output file",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]


@dataclass
class DosPlotDraft:
    """Persistent settings for a DOS or PDOS plot form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    source_file: str | None = None
    output: str | None = None
    force: bool = False
    show: bool = False
    prefix_ambiguous: bool = False

    def argv(self, kind: str) -> list[str]:
        argv = ["dos", "plot", "--dir", self.directory, "--kind", kind]
        if self.config:
            argv += ["--config", self.config]
        if self.prefix:
            argv += ["--prefix", self.prefix]
        if self.outdir:
            argv += ["--outdir", self.outdir]
        if self.source_file:
            argv += ["--file", self.source_file]
        if self.output:
            argv += ["-o", self.output]
            if self.force:
                argv.append("--force")
        if self.show:
            argv.append("--show")
        return argv

    def header_lines(self, kind: str) -> list[str]:
        return [
            "DOS plot",
            "Current settings:",
            f"  Kind      = {kind}",
            _summary_line(f"  Directory = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix    = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(f"  Outdir    = {self.outdir or '-'}", keys=("Outdir override",)),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("DOS/PDOS file",)),
            _summary_line(
                f"  Output    = {self.output or 'dos.png (default)'}",
                keys=("Output image",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
            _summary_line(
                f"  Show      = {'yes' if self.show else 'no'}",
                keys=("Show figure",),
            ),
        ]


@dataclass
class OtherResultsDraft:
    """Persistent settings for one optics/PAO/EPC result form."""

    family: str
    action: str
    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    source_file: str | None = None
    kind: str | None = None
    output_format: str = "csv"
    component: str = "all"
    part: str = "both"
    output: str | None = None
    force: bool = False
    show: bool = False
    prefix_ambiguous: bool = False

    def argv(self) -> list[str]:
        argv = [self.family, self.action, "--dir", self.directory]
        if self.family in {"optics", "pao"}:
            if self.config:
                argv += ["--config", self.config]
            if self.prefix:
                argv += ["--prefix", self.prefix]
            if self.outdir:
                argv += ["--outdir", self.outdir]
        if self.source_file:
            argv += ["--file", self.source_file]
        if self.family in {"pao", "epc"} and self.kind:
            argv += ["--kind", self.kind]
        if self.action == "extract":
            argv += ["--format", self.output_format]
        elif self.family in {"optics", "pao"}:
            argv += ["--component", self.component, "--part", self.part]
        if self.output:
            argv += ["-o", self.output]
            if self.force:
                argv.append("--force")
        if self.action == "plot" and self.show:
            argv.append("--show")
        return argv

    def header_lines(self) -> list[str]:
        effective_family = _OTHER_FAMILY_LABELS[self.family]
        lines = [
            f"{effective_family} {self.action}",
            "Current settings:",
            _summary_line(f"  Directory = {self.directory}", keys=("Result directory",)),
        ]
        if self.family in {"optics", "pao"}:
            lines.extend(
                [
                    _summary_line(
                        f"  Config    = {self.config or '-'}",
                        keys=("Config file (optional; default ares.toml)",),
                    ),
                    _summary_line(
                        f"  Prefix    = {self.prefix or '-'}",
                        required=self.prefix_ambiguous,
                        keys=("Prefix override (optional)",),
                    ),
                    _summary_line(
                        f"  Outdir    = {self.outdir or '-'}",
                        keys=("Outdir override (optional)",),
                    ),
                ]
            )
        lines.append(
            _summary_line(
                f"  File      = {self.source_file or '-'}",
                keys=("Result file (optional; blank uses directory lookup)",),
            )
        )
        if self.family in {"pao", "epc"}:
            lines.append(
                _summary_line(
                    f"  Kind      = {self.kind or '-'}",
                    keys=("Result kind",),
                )
            )
        if self.action == "extract":
            lines.append(
                _summary_line(
                    f"  Format    = {self.output_format}",
                    keys=("Format (csv/tsv/json)",),
                )
            )
            default_output = "stdout"
        else:
            if self.family in {"optics", "pao"}:
                lines.extend(
                    [
                        _summary_line(
                            f"  Component = {self.component}",
                            keys=("Component (all/xx/yy/zz/xy/xz/yz)",),
                        ),
                        _summary_line(
                            f"  Part      = {self.part}",
                            keys=("Part (real/imag/both)",),
                        ),
                    ]
                )
            default_output = (
                "optics.png"
                if self.family == "optics"
                else f"{self.family}_{(self.kind or 'result').replace('-', '_')}.png"
            )
        lines.append(
            _summary_line(
                f"  Output    = {self.output or default_output}",
                keys=(
                    "Output file (blank for stdout)"
                    if self.action == "extract"
                    else "Output image (blank for default name)",
                ),
            )
        )
        lines.append(
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            )
        )
        if self.action == "plot":
            lines.append(
                _summary_line(
                    f"  Show      = {'yes' if self.show else 'no'}",
                    keys=("Show figure",),
                )
            )
        return lines


_OTHER_FAMILY_LABELS = {
    "optics": "ARES optics",
    "pao": "ares-pao",
    "epc": "ARES-EPC",
}


@dataclass
class EpcInputDraft:
    """Persistent settings for the ARES-EPC input-generation form."""

    source: str | None = None
    calc_type: str = "phonon"
    calc_method: str = "nondiagonal"
    calc_run: str = "preprocess"
    q_mesh: str = ""
    k_mesh: str = ""
    super_matrix: str = ""
    extra: str = ""
    output: str | None = None
    force: bool = False

    def argv(self) -> list[str]:
        argv = ["epc", "input", "--calc-type", self.calc_type]
        if self.source and self.calc_type != "superconductor":
            argv += ["--from", self.source]
        if self.calc_method:
            argv += ["--calc-method", self.calc_method]
        if self.calc_type != "superconductor":
            argv += ["--calc-run", self.calc_run]
            if self.calc_method == "diagonal":
                if self.super_matrix:
                    argv += ["--supermatrix", *self.super_matrix.split()]
            elif self.q_mesh:
                argv += ["--qmesh", *self.q_mesh.split()]
            if self.calc_type == "elph" and self.k_mesh:
                argv += ["--kmesh", *self.k_mesh.split()]
        for item in self.extra.split(";"):
            if item.strip():
                argv += ["--set", item.strip()]
        if self.output:
            argv += ["-o", self.output]
        if self.force:
            argv.append("--force")
        return argv

    def resolved_output(self) -> str:
        return self.output or default_epc_output(self.calc_type)

    def header_lines(self) -> list[str]:
        lines = ["ARES-EPC input generation", "Current settings:"]
        if self.calc_type != "superconductor":
            lines.append(
                _summary_line(
                    f"  Source    = {self.source or '-'}",
                    required=not self.source,
                    keys=("Source ARES TOML (structFile)",),
                )
            )
        lines.extend(
            [
                _summary_line(
                    f"  Calculation = {self.calc_type}",
                    keys=("Calculation",),
                ),
                _summary_line(
                    f"  Method    = {self.calc_method}",
                    keys=("Method",),
                ),
            ]
        )
        if self.calc_type != "superconductor":
            lines.append(
                _summary_line(
                    f"  Run       = {self.calc_run}",
                    keys=("Run stage",),
                )
            )
            if self.calc_method == "diagonal":
                lines.append(
                    _summary_line(
                        f"  SuperMatrix = {self.super_matrix or '-'}",
                        required=not self.super_matrix,
                        keys=("SuperMatrix (9 integers)",),
                    )
                )
            else:
                lines.append(
                    _summary_line(
                        f"  qMesh     = {self.q_mesh or '-'}",
                        required=not self.q_mesh,
                        keys=("q mesh (NX NY NZ)",),
                    )
                )
            if self.calc_type == "elph":
                lines.append(
                    _summary_line(
                        f"  kMesh     = {self.k_mesh or '-'}",
                        keys=("k mesh (NX NY NZ)",),
                    )
                )
        lines.extend(
            [
                _summary_line(
                    f"  Extra     = {self.extra or '-'}",
                    keys=("Extra settings (key=value; ...)",),
                ),
                _summary_line(
                    f"  Output    = {self.resolved_output()}",
                    keys=("Output config",),
                ),
                _summary_line(
                    f"  Overwrite = {'yes' if self.force else 'no'}",
                    keys=("Overwrite output",),
                ),
            ]
        )
        return lines


@dataclass
class ConfigCheckDraft:
    """Persistent settings for the config-check menu form."""

    config: str = "ares.toml"
    json_output: bool = False

    def argv(self) -> list[str]:
        argv = ["config", "check", self.config]
        if self.json_output:
            argv.append("--json")
        return argv

    def header_lines(self) -> list[str]:
        return [
            "Check configuration",
            "Current settings:",
            _summary_line(f"  Config = {self.config}", keys=("Configuration file",)),
            _summary_line(
                f"  JSON   = {'yes' if self.json_output else 'no'}",
                keys=("JSON output",),
            ),
        ]


@dataclass
class ConfigApplyDraft:
    """Persistent settings for the config-apply menu form."""

    target: str = "ares.toml"
    fragment: str | None = None
    replace: bool = False
    dry_run: bool = False

    def argv(self) -> list[str]:
        if not self.fragment:
            raise ValueError("fragment file is not set")
        argv = ["config", "apply", "--target", self.target, "--fragment", self.fragment]
        if self.replace:
            argv.append("--replace")
        if self.dry_run:
            argv.append("--dry-run")
        return argv

    def header_lines(self) -> list[str]:
        return [
            "Apply section fragment",
            "Current settings:",
            _summary_line(f"  Target   = {self.target}", keys=("Target config",)),
            _summary_line(
                f"  Fragment = {self.fragment or '-'}",
                required=not self.fragment,
                keys=("Fragment file",),
            ),
            _summary_line(
                f"  Replace  = {'yes' if self.replace else 'no'}",
                keys=("Replace existing section",),
            ),
            _summary_line(
                f"  Dry run  = {'yes' if self.dry_run else 'no'}",
                keys=("Dry run",),
            ),
        ]


@dataclass
class StructureDraft:
    """Currently selected structure file for the structure-editing menu."""

    source: str | None = None
    supercell: SupercellDraft = field(default_factory=SupercellDraft)
    fix: FixAtomsDraft = field(default_factory=FixAtomsDraft)
    vacuum: VacuumDraft = field(default_factory=VacuumDraft)
    center: CenterDraft = field(default_factory=CenterDraft)

    def current_source(self) -> str:
        return self.source or "ares.cell"

    def summary(self) -> str:
        if self.source:
            return self.source
        return "ares.cell (default)"


@dataclass
class MenuContext:
    """Per-session menu state; it does not persist to disk."""

    execute: Callable[[Sequence[str]], int]
    preflight: Callable[[Sequence[str]], int] | None = None
    field_touched: dict[str, set[str]] = field(default_factory=dict)
    config_init: ConfigInitDraft = field(default_factory=ConfigInitDraft)
    structure: StructureDraft = field(default_factory=StructureDraft)
    inspect: InspectDraft = field(default_factory=InspectDraft)
    bands_extract: BandsExtractDraft = field(default_factory=BandsExtractDraft)
    bands_plot: BandsPlotDraft = field(default_factory=BandsPlotDraft)
    dos_extract_total: DosExtractDraft = field(default_factory=DosExtractDraft)
    dos_extract_pdos: DosExtractDraft = field(default_factory=DosExtractDraft)
    dos_plot_total: DosPlotDraft = field(default_factory=DosPlotDraft)
    dos_plot_pdos: DosPlotDraft = field(default_factory=DosPlotDraft)
    other_optics_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("optics", "extract")
    )
    other_optics_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("optics", "plot")
    )
    other_pao_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("pao", "extract", kind="bands")
    )
    other_pao_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("pao", "plot", kind="bands")
    )
    other_epc_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("epc", "extract", kind="phonon-spectrum")
    )
    other_epc_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("epc", "plot", kind="phonon-spectrum")
    )
    epc_input: EpcInputDraft = field(default_factory=EpcInputDraft)
    nscf: NscfDraft = field(default_factory=NscfDraft)
    config_check: ConfigCheckDraft = field(default_factory=ConfigCheckDraft)
    config_apply: ConfigApplyDraft = field(default_factory=ConfigApplyDraft)
    pao_projection: PaoModelDraft = field(default_factory=PaoModelDraft)
    pao_uv: PaoModelDraft = field(default_factory=lambda: PaoModelDraft(pao=PaoDraft(acbn0=True)))
    pao_properties: PaoPropertyDraft = field(default_factory=PaoPropertyDraft)
    screen: _Screen = field(default_factory=lambda: _Screen())


@dataclass(frozen=True)
class MenuItem:
    label: str
    action: Callable[[MenuContext], None] | None = None
    node: MenuNode | None = None


@dataclass(frozen=True)
class MenuNode:
    title: str
    items: tuple[MenuItem, ...]


@dataclass(frozen=True)
class _FormField:
    label: str
    edit: Callable[[MenuContext], None]
    required: Callable[[], bool] | None = None
    warning: Callable[[], bool] | None = None


class _Screen:
    """Small fixed menu/prompt region; it never enters a full-screen TUI mode."""

    def __init__(self) -> None:
        self._lines = 0
        self._form_lines = 0
        self._command_lines = 0
        self._notice: str | None = None
        self._notice_hint: str | None = None
        self._options: list[tuple[int, str]] = []
        self._parent_options: list[tuple[int, str]] = []
        self._header: Callable[[], Sequence[str]] | None = None
        self._ansi = bool(sys.stdin.isatty() and sys.stdout.isatty())

    def set_menu_options(self, options: Sequence[tuple[int, str]]) -> None:
        self._options = list(options)

    def set_parent_options(self, options: Sequence[tuple[int, str]]) -> None:
        self._parent_options = list(options)

    def clear_parent_options(self) -> None:
        self._parent_options = []

    def option(self, *prefixes: str) -> tuple[int, str] | None:
        candidates = [prefix.lower() for prefix in prefixes]
        for number, label in [*self._options, *self._parent_options]:
            if label.lower().startswith(tuple(candidates)):
                return number, label
        return None

    def options(self) -> list[tuple[int, str]]:
        return [*self._options, *self._parent_options]

    def set_notice(self, message: str, hint: str | None = None) -> None:
        self._notice = message
        self._notice_hint = hint

    def clear_notice(self) -> None:
        self._notice = None
        self._notice_hint = None

    def set_header(self, header: Callable[[], Sequence[str]]) -> None:
        self._header = header

    def clear_header(self) -> None:
        self._header = None

    def has_header(self) -> bool:
        return self._header is not None

    def _header_lines(self) -> list[str]:
        lines = [] if self._header is None else [*self._header()]
        if self._notice:
            lines.extend(
                _color_line(line, _COLOR_ERROR, sys.stdout)
                for line in _wrapped_prefixed("!!! ERROR ", self._notice, enabled=self._ansi)
            )
            if self._notice_hint:
                lines.extend(
                    _color_line(line, _COLOR_ERROR, sys.stdout)
                    for line in _wrapped_prefixed(
                        "    HINT ", self._notice_hint, enabled=self._ansi
                    )
                )
        if lines:
            lines.append("")
        return lines

    def clear_form(self) -> None:
        if self._form_lines and self._ansi:
            sys.stdout.write(f"\033[{self._form_lines}A\r\033[J")
            sys.stdout.flush()
        self._form_lines = 0

    def clear_command(self) -> None:
        """Remove the previous command preview and its diagnostics."""

        if self._command_lines and self._ansi:
            sys.stdout.write(f"\033[{self._command_lines}A\r\033[J")
            sys.stdout.flush()
        self._command_lines = 0

    def set_command_lines(self, count: int) -> None:
        self._command_lines = max(0, count)

    def clear(self) -> None:
        self.clear_form()
        if self._lines and self._ansi:
            sys.stdout.write(f"\033[{self._lines}A\r\033[J")
            sys.stdout.flush()
        self._lines = 0

    def prompt(self, prompt: str) -> str:
        self.clear_form()
        lines = [*self._header_lines(), *prompt.splitlines()]
        for line in lines:
            print(line)
        value = _read("> ")
        self._form_lines = sum(_line_rows(line) for line in lines) + _line_rows("> " + value)
        return value

    def error(self, message: str, hint: str | None = None) -> None:
        self.set_notice(message, hint)

    def draw(self, lines: Sequence[str], prompt: str = "Select: ") -> None:
        self.clear()
        full_lines = [*self._header_lines(), *lines]
        for line in full_lines:
            print(line)
        print(prompt)
        self._lines = sum(_line_rows(line) for line in full_lines) + _line_rows(prompt) + 1

    def read(self) -> str:
        value = _read("> ")
        self._lines += _line_rows("> " + value) - 1
        return value


_ACTIVE_SCREEN: ContextVar[_Screen | None] = ContextVar("_ACTIVE_SCREEN", default=None)
_ACTIVE_TOUCHED: ContextVar[set[str] | None] = ContextVar("_ACTIVE_TOUCHED", default=None)


def _summary_line(
    text: str,
    *,
    required: bool = False,
    warning: bool = False,
    keys: Sequence[str] = (),
) -> str:
    if warning:
        return _color_line(text, _COLOR_WARNING, sys.stdout)
    if required:
        return _color_line(text, _COLOR_ERROR, sys.stdout)
    touched = _ACTIVE_TOUCHED.get() or set()
    if any(any(label == key or label.startswith(key) for label in touched) for key in keys):
        return _color_line(text, _COLOR_SUCCESS, sys.stdout)
    return text


def _prompt_read(prompt: str) -> str:
    screen = _ACTIVE_SCREEN.get()
    if screen is not None:
        return screen.prompt(prompt)
    return _read(prompt)


def _prompt_error(message: str) -> None:
    screen = _ACTIVE_SCREEN.get()
    if screen is not None:
        screen.error(message)
    else:
        _print_error(message)


def _accept_prompt() -> None:
    screen = _ACTIVE_SCREEN.get()
    if screen is not None:
        screen.clear_notice()


def _read(prompt: str = "") -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt) as error:
        print()
        raise _MenuQuit from error


def _finite_float(value: str, what: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise ValueError(f"{what} must be a number") from error
    if not math.isfinite(number):
        raise ValueError(f"{what} must be finite")
    return number


def _int_triplet(
    what: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain exactly 3 integers")
        numbers: list[int] = []
        for part in parts:
            try:
                number = int(part)
            except ValueError as error:
                raise ValueError(f"{what} must contain only integers") from error
            if minimum is not None and number < minimum:
                raise ValueError(f"{what} values must be >= {minimum}")
            if maximum is not None and number > maximum:
                raise ValueError(f"{what} values must be <= {maximum}")
            numbers.append(number)
        return " ".join(str(number) for number in numbers)

    return validate


def _float_triplet(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain exactly 3 numbers")
        numbers = [_finite_float(part, what) for part in parts]
        return " ".join(str(number) for number in numbers)

    return validate


def _positive_int(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if number < 1:
            raise ValueError(f"{what} must be >= 1")
        return str(number)

    return validate


def _int_at_least(what: str, minimum: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if number < minimum:
            raise ValueError(f"{what} must be >= {minimum}")
        return str(number)

    return validate


def _int_in_range(what: str, minimum: int, maximum: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = int(value)
        except ValueError as error:
            raise ValueError(f"{what} must be an integer") from error
        if not minimum <= number <= maximum:
            raise ValueError(f"{what} must be in {minimum}..={maximum}")
        return str(number)

    return validate


def _unit_interval(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            number = float(value)
        except ValueError as error:
            raise ValueError(f"{what} must be a number") from error
        if not 0.0 <= number <= 1.0:
            raise ValueError(f"{what} must be in [0, 1]")
        return str(number)

    return validate


def _ask_pao_projection_args(draft: PaoDraft) -> None:
    draft.basis = _ask_choice(
        "PAO basis\n"
        "  auto: choose automatically; upf: use UPF projectors\n"
        "  generated: generate projectors",
        PAO_BASIS_OPTIONS,
        default=draft.basis,
    )
    draft.threshold = _ask_text(
        "PAO threshold (0-1; e.g. 0.95)",
        default=draft.threshold,
        validator=_unit_interval("PAO threshold"),
    )
    draft.shift = _ask_choice(
        "PAO shift (projector/overlap/none)",
        PAO_SHIFT_OPTIONS,
        default=draft.shift,
    )
    draft.nspinor = _ask_choice(
        "PAO nspinor (1=scalar, 2=spinor)",
        ("1", "2"),
        default=draft.nspinor,
    )
    draft.interp = _ask_yes_no("Enable PAO interpolation?", default=draft.interp)


def _ask_pao_model_args(draft: PaoDraft) -> list[str]:
    _ask_pao_projection_args(draft)
    draft.acbn0 = _ask_yes_no("Enable ACBN0 U iteration?", default=draft.acbn0)
    if not draft.acbn0:
        return draft.argv()
    draft.acbn0_max_iter = _ask_text(
        "ACBN0 max iterations",
        default=draft.acbn0_max_iter,
        validator=_int_in_range("ACBN0 max iterations", 1, 100),
    )
    draft.acbn0_restart = _ask_choice(
        "PAO ACBN0 restart (off/save/load)",
        PAO_ACBN0_RESTART_OPTIONS,
        default=draft.acbn0_restart,
    )
    if draft.acbn0_restart != "off":
        draft.acbn0_restart_dir = _ask_text(
            "ACBN0 restart directory (save/load path)",
            default=draft.acbn0_restart_dir,
        )
        if draft.acbn0_restart == "load":
            draft.acbn0_max_iter = "1"
    draft.eacbn0 = _ask_yes_no("Enable eACBN0 U/V iteration?", default=draft.eacbn0)
    if not draft.eacbn0:
        draft.hubbard_card = _ask_yes_no(
            "Write Hubbard card file?",
            default=draft.hubbard_card,
        )
        return draft.argv()
    draft.eacbn0_max_iter = _ask_text(
        "eACBN0 max iterations",
        default=draft.eacbn0_max_iter,
        validator=_int_in_range("eACBN0 max iterations", 1, 100),
    )
    if draft.acbn0_restart == "load":
        draft.eacbn0_max_iter = "1"
    draft.eacbn0_v_cutoff = _ask_text(
        "eACBN0 V cutoff (Angstrom; e.g. 2.6)",
        default=draft.eacbn0_v_cutoff,
        validator=_positive_float("eACBN0 V cutoff"),
    )
    draft.eacbn0_pairs = _ask_clearable("eACBN0 pairs file (optional)", draft.eacbn0_pairs)
    draft.hubbard_card = _ask_yes_no("Write Hubbard card file?", default=draft.hubbard_card)
    return draft.argv()


def _ask_pao_args(draft: PaoDraft) -> list[str]:
    return _ask_pao_model_args(draft)


def _ask_optics_args(draft: OpticsDraft) -> list[str]:
    draft.mode = _ask_choice(
        "Optics input\n"
        "  direct: enter the frequency window here\n"
        "  fragment: read [OPT] from a file",
        ("direct", "fragment"),
        default=draft.mode,
    )
    if draft.mode == "fragment":
        draft.fragment = _ask_text(
            "Optics fragment file ([OPT] TOML section)",
            default=draft.fragment,
            validator=_validate_file,
        )
    else:
        draft.omega_max = _ask_text(
            "Optics omega_max (Ha; upper energy window)",
            default=draft.omega_max,
            validator=_positive_float("omega_max"),
        )
        draft.npoints = _ask_text(
            "Optics npoints (number of frequency points)",
            default=draft.npoints,
            validator=_int_at_least("npoints", 2),
        )
        draft.broadening = _ask_text(
            "Optics broadening (Ha; smearing width)",
            default=draft.broadening,
            validator=_positive_float("broadening"),
        )
    return draft.argv()


def _positive_float(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        number = _finite_float(value, what)
        if number <= 0:
            raise ValueError(f"{what} must be > 0")
        return str(number)

    return validate


def _nonnegative_float(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        number = _finite_float(value, what)
        if number < 0:
            raise ValueError(f"{what} must be >= 0")
        return str(number)

    return validate


def _validate_file(value: str) -> str:
    if not Path(value).is_file():
        raise ValueError(f"file not found: {value}")
    return value


def _validate_generators(value: str) -> str:
    try:
        parse_generators(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _validate_manual_path(value: str) -> str:
    try:
        parse_manual_path(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _int_pair(what: str, *, minimum: int | None = None) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 2:
            raise ValueError(f"{what} must contain exactly 2 integers")
        numbers: list[int] = []
        for part in parts:
            try:
                number = int(part)
            except ValueError as error:
                raise ValueError(f"{what} must contain only integers") from error
            if minimum is not None and number < minimum:
                raise ValueError(f"{what} values must be >= {minimum}")
            numbers.append(number)
        return " ".join(str(number) for number in numbers)

    return validate


def _finite_number(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        return str(_finite_float(value, what))

    return validate


def _float_pair(what: str, *, increasing: bool = False) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 2:
            raise ValueError(f"{what} must contain exactly 2 numbers")
        low = _finite_float(parts[0], what)
        high = _finite_float(parts[1], what)
        if increasing and low >= high:
            raise ValueError(f"{what} lower bound must be less than upper bound")
        return f"{low} {high}"

    return validate


def _window(
    what: str,
    *,
    minimum_count: int,
    strict_order: bool,
    positive_low: bool = False,
) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if len(parts) != 3:
            raise ValueError(f"{what} must contain LOW HIGH COUNT")
        low = _finite_float(parts[0], what)
        high = _finite_float(parts[1], what)
        count_value = _finite_float(parts[2], what)
        if not count_value.is_integer():
            raise ValueError(f"{what} COUNT must be an integer")
        count = int(count_value)
        if count < minimum_count:
            raise ValueError(f"{what} COUNT must be >= {minimum_count}")
        if strict_order and low >= high:
            raise ValueError(f"{what} lower bound must be less than upper bound")
        if not strict_order and high < low:
            raise ValueError(f"{what} upper bound must be >= lower bound")
        if positive_low and low <= 0:
            raise ValueError(f"{what} lower bound must be > 0")
        return f"{low} {high} {count}"

    return validate


def _doping_values(what: str) -> Callable[[str], str]:
    def validate(value: str) -> str:
        parts = value.split()
        if not parts:
            raise ValueError(f"{what} must contain at least one concentration")
        numbers: list[str] = []
        for part in parts:
            number = _finite_float(part, what)
            if number == 0 or abs(number) > 1.0e23:
                raise ValueError(f"{what} values must be non-zero and at most 1e23 cm^-3")
            numbers.append(str(number))
        return " ".join(numbers)

    return validate


@dataclass(frozen=True)
class _PaoPropertyParameter:
    key: str
    flag: str
    label: str
    group: str
    kind: str
    prompt: str
    validator: Callable[[str], str] | None = None
    choices: tuple[str, ...] = ()


_PAO_PARAMETER_DEFAULTS: dict[str, object] = {}
for _defaults in PAO_PROPERTY_DEFAULTS.values():
    _PAO_PARAMETER_DEFAULTS.update(_defaults)
_PAO_TOPOLOGY_MODES = tuple(word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_mode"])
_PAO_TOPOLOGY_PLANES = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_plane"]
)


def _default_suffix(key: str) -> str:
    value = _PAO_PARAMETER_DEFAULTS.get(key)
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        text = " ".join(str(item) for item in value)
    else:
        text = str(value)
    return f" (ARES default: {text})"


def _pao_spec(
    key: str,
    flag: str,
    label: str,
    group: str,
    kind: str,
    prompt: str,
    *,
    validator: Callable[[str], str] | None = None,
    choices: tuple[str, ...] = (),
) -> _PaoPropertyParameter:
    return _PaoPropertyParameter(key, flag, label, group, kind, prompt, validator, choices)


_PAO_PROPERTY_PARAMETERS: tuple[_PaoPropertyParameter, ...] = (
    _pao_spec(
        "pao_adaptive",
        "--pao-adaptive",
        "adaptive broadening",
        "general",
        "bool",
        "Enable adaptive broadening? (ARES default: off)",
    ),
    _pao_spec(
        "pao_adaptive_alpha",
        "--pao-adaptive-alpha",
        "adaptive alpha",
        "general",
        "value",
        "Adaptive broadening alpha (positive; optional)",
        validator=_positive_float("adaptive alpha"),
    ),
    _pao_spec(
        "pao_adaptive_floor_ev",
        "--pao-adaptive-floor-ev",
        "adaptive floor",
        "general",
        "value",
        "Adaptive broadening floor (eV; >= 0; optional)",
        validator=_nonnegative_float("adaptive floor"),
    ),
    _pao_spec(
        "pao_temperature_k",
        "--pao-temperature-k",
        "temperature",
        "general",
        "value",
        "Temperature (K)" + _default_suffix("pao_temperature_k"),
        validator=_nonnegative_float("temperature"),
    ),
    _pao_spec(
        "pao_tau_fs",
        "--pao-tau-fs",
        "relaxation time",
        "general",
        "value",
        "Relaxation time tau (fs)" + _default_suffix("pao_tau_fs"),
        validator=_positive_float("tau"),
    ),
    _pao_spec(
        "pao_dos_grid",
        "--pao-dos-grid",
        "DOS grid",
        "dos",
        "multi",
        "DOS k-grid (NX NY NZ; optional; e.g. 4 4 4)",
        validator=_int_triplet("DOS k-grid", minimum=1),
    ),
    _pao_spec(
        "pao_dos_energy",
        "--pao-dos-energy",
        "DOS energy window",
        "dos",
        "multi",
        "DOS energy window (EMIN EMAX N; eV)" + _default_suffix("pao_dos_energy"),
        validator=_window("DOS energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_dos_delta",
        "--pao-dos-delta",
        "DOS broadening",
        "dos",
        "value",
        "DOS fixed broadening (eV)" + _default_suffix("pao_dos_delta"),
        validator=_positive_float("DOS broadening"),
    ),
    _pao_spec(
        "pao_optics_grid",
        "--pao-optics-grid",
        "optics grid",
        "optics",
        "multi",
        "Optics k-grid (NX NY NZ; optional; e.g. 4 4 4)",
        validator=_int_triplet("optics k-grid", minimum=1),
    ),
    _pao_spec(
        "pao_optics_energy",
        "--pao-optics-energy",
        "optics energy window",
        "optics",
        "multi",
        "Optics energy window (EMIN EMAX N; eV)" + _default_suffix("pao_optics_energy"),
        validator=_window("optics energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_optics_eta_ev",
        "--pao-optics-eta-ev",
        "optics eta",
        "optics",
        "value",
        "Optics eta broadening (eV)" + _default_suffix("pao_optics_eta_ev"),
        validator=_positive_float("optics eta"),
    ),
    _pao_spec(
        "pao_optics_intrasmear_ev",
        "--pao-optics-intrasmear-ev",
        "optics intrasmear",
        "optics",
        "value",
        "Optics intraband smearing (eV)" + _default_suffix("pao_optics_intrasmear_ev"),
        validator=_positive_float("optics intrasmear"),
    ),
    _pao_spec(
        "pao_optics_degauss_ev",
        "--pao-optics-degauss-ev",
        "optics degauss",
        "optics",
        "value",
        "Optics Gaussian degauss (eV)" + _default_suffix("pao_optics_degauss_ev"),
        validator=_positive_float("optics degauss"),
    ),
    _pao_spec(
        "pao_jdos_smeartype",
        "--pao-jdos-smeartype",
        "JDOS smearing kernel",
        "optics",
        "choice",
        "JDOS smearing kernel" + _default_suffix("pao_jdos_smeartype"),
        choices=("gauss", "lorentz"),
    ),
    _pao_spec(
        "pao_transport_t",
        "--pao-transport-t",
        "transport temperature scan",
        "transport",
        "multi",
        "Transport temperature scan (LOW HIGH N; optional; LOW > 0)",
        validator=_window(
            "transport temperature scan", minimum_count=1, strict_order=False, positive_low=True
        ),
    ),
    _pao_spec(
        "pao_transport_mu",
        "--pao-transport-mu",
        "transport chemical-potential scan",
        "transport",
        "multi",
        "Transport chemical-potential scan (LOW HIGH N; optional)",
        validator=_window("transport chemical-potential scan", minimum_count=1, strict_order=False),
    ),
    _pao_spec(
        "pao_transport_energy",
        "--pao-transport-energy",
        "transport energy window",
        "transport",
        "multi",
        "Transport energy window (EMIN EMAX N; eV)" + _default_suffix("pao_transport_energy"),
        validator=_window("transport energy window", minimum_count=1, strict_order=False),
    ),
    _pao_spec(
        "pao_topology_mode",
        "--pao-topology-mode",
        "topology mode",
        "topology",
        "choice",
        "Topology mode" + _default_suffix("pao_topology_mode"),
        choices=_PAO_TOPOLOGY_MODES,
    ),
    _pao_spec(
        "pao_topology_plane",
        "--pao-topology-plane",
        "topology plane",
        "topology",
        "choice",
        "Topology plane" + _default_suffix("pao_topology_plane"),
        choices=_PAO_TOPOLOGY_PLANES,
    ),
    _pao_spec(
        "pao_topology_grid",
        "--pao-topology-grid",
        "topology grid",
        "topology",
        "multi",
        "Topology sampling grid (N1 N2; optional)",
        validator=_int_pair("topology grid", minimum=1),
    ),
    _pao_spec(
        "pao_topology_path",
        "--pao-topology-path",
        "topology path file",
        "topology",
        "value",
        "Topology path file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_topology_search",
        "--pao-topology-search",
        "topology search box",
        "topology",
        "multi",
        "Weyl search box (N1 N2 N3)" + _default_suffix("pao_topology_search"),
        validator=_int_triplet("topology search box", minimum=1),
    ),
    _pao_spec(
        "pao_topology_nocc",
        "--pao-topology-nocc",
        "topology occupation override",
        "topology",
        "value",
        "Occupation override (positive integer; optional)",
        validator=_positive_int("occupation override"),
    ),
    _pao_spec(
        "pao_topology_k3",
        "--pao-topology-k3",
        "topology k3",
        "topology",
        "value",
        "Topology plane k3 (crystal coordinate)" + _default_suffix("pao_topology_k3"),
        validator=_finite_number("topology k3"),
    ),
    _pao_spec(
        "pao_conductivity_energy",
        "--pao-conductivity-energy",
        "conductivity energy window",
        "conductivity",
        "multi",
        "Conductivity energy window (EMIN EMAX N; eV)" + _default_suffix("pao_conductivity_energy"),
        validator=_window("conductivity energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_conductivity_delta_ev",
        "--pao-conductivity-delta-ev",
        "conductivity broadening",
        "conductivity",
        "value",
        "Conductivity broadening (eV)" + _default_suffix("pao_conductivity_delta_ev"),
        validator=_positive_float("conductivity broadening"),
    ),
    _pao_spec(
        "pao_fermi_surface",
        "--pao-fermi-surface",
        "Fermi-surface window",
        "other",
        "multi",
        "Fermi-surface window (DOWN UP; eV; optional)",
        validator=_float_pair("Fermi-surface window", increasing=True),
    ),
    _pao_spec(
        "pao_doping",
        "--pao-doping",
        "doping concentrations",
        "other",
        "multi",
        "Doping concentrations (cm^-3; one or more; e.g. 1e19 -1e19)",
        validator=_doping_values("doping concentrations"),
    ),
    _pao_spec(
        "pao_doping_energy",
        "--pao-doping-energy",
        "doping energy window",
        "other",
        "multi",
        "Doping energy window (EMIN EMAX N; eV)" + _default_suffix("pao_doping_energy"),
        validator=_window("doping energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_pbands",
        "--pao-pbands",
        "pbands path file",
        "other",
        "value",
        "pbands path file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_wavefunction",
        "--pao-wavefunction",
        "wavefunction file",
        "other",
        "value",
        "Wavefunction file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_atomic_proj",
        "--pao-atomic-proj",
        "atomic projection file",
        "other",
        "value",
        "Atomic projection file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_scattering",
        "--pao-scattering",
        "scattering file",
        "other",
        "value",
        "Scattering JSON file (optional)",
        validator=_validate_file,
    ),
)


def _pao_parameter_argv(parameters: dict[str, str]) -> list[str]:
    args: list[str] = []
    for spec in _PAO_PROPERTY_PARAMETERS:
        value = parameters.get(spec.key)
        if value is None:
            continue
        if spec.kind == "bool":
            args.append(spec.flag)
        elif spec.kind == "multi":
            args += [spec.flag, *value.split()]
        else:
            args += [spec.flag, value]
    return args


def _ask_pao_parameter(draft: PaoPropertyDraft, spec: _PaoPropertyParameter) -> None:
    current = draft.parameters.get(spec.key)
    if spec.kind == "bool":
        enabled = _ask_yes_no(spec.prompt, default=current is not None)
        if enabled:
            draft.parameters[spec.key] = "true"
        else:
            draft.parameters.pop(spec.key, None)
        return
    if spec.kind == "choice":
        selected = _ask_choice(
            spec.prompt,
            ("default", *spec.choices),
            default=current,
            allow_empty=True,
        )
        if selected in {"", "default"}:
            draft.parameters.pop(spec.key, None)
        else:
            draft.parameters[spec.key] = selected
        return
    value = _ask_clearable(spec.prompt, current, spec.validator)
    if value is None:
        draft.parameters.pop(spec.key, None)
    else:
        draft.parameters[spec.key] = value


def _edit_pao_parameter_group(ctx: MenuContext, group: str) -> None:
    draft = ctx.pao_properties
    for spec in _PAO_PROPERTY_PARAMETERS:
        if spec.group == group:
            _ask_pao_parameter(draft, spec)


def _edit_pao_general_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "general")


def _edit_pao_dos_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "dos")


def _edit_pao_optics_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "optics")


def _edit_pao_transport_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "transport")


def _edit_pao_topology_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "topology")


def _edit_pao_conductivity_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "conductivity")


def _edit_pao_other_parameters(ctx: MenuContext) -> None:
    _edit_pao_parameter_group(ctx, "other")


_PAO_PARAMETER_MENU = MenuNode(
    "PAO function parameters (unset controls use ARES defaults)",
    (
        MenuItem("Broadening and thermal", action=_edit_pao_general_parameters),
        MenuItem("DOS parameters", action=_edit_pao_dos_parameters),
        MenuItem("Optics parameters", action=_edit_pao_optics_parameters),
        MenuItem("Transport parameters", action=_edit_pao_transport_parameters),
        MenuItem("Topology parameters", action=_edit_pao_topology_parameters),
        MenuItem("Conductivity parameters", action=_edit_pao_conductivity_parameters),
        MenuItem("Fermi surface, doping, and task files", action=_edit_pao_other_parameters),
    ),
)


def _entry(value: str, what: str, count: int) -> list[str]:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) != count or any(not part for part in parts):
        raise ValueError(f"{what} must contain {count} non-empty ':'-separated fields")
    return parts


def _validate_magnetization_entry(value: str) -> str:
    _label, raw = _entry(value, "starting magnetization", 2)
    _finite_float(raw, "starting magnetization value")
    return value


def _validate_spin_angle_entry(value: str) -> str:
    _label, angle1, angle2 = _entry(value, "spin angle", 3)
    _finite_float(angle1, "spin angle")
    _finite_float(angle2, "spin angle")
    return value


def _validate_species_entry(value: str) -> str:
    _label, _pseudo = _entry(value, "species entry", 2)
    return value


def _validate_hubbard_entry(value: str) -> str:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) not in (3, 4) or any(not part for part in parts):
        raise ValueError("Hubbard entry must be TARGET:ORBITAL:U[:J]")
    u = float(_finite_float(parts[2], "Hubbard U"))
    j = float(_finite_float(parts[3], "Hubbard J")) if len(parts) == 4 else 0.0
    if u < 0 or j < 0 or j > u:
        raise ValueError("Hubbard U/J must satisfy 0 <= J <= U")
    return value


def _validate_atom_hubbard_entry(value: str) -> str:
    parts = [part.strip() for part in value.split(":")]
    if len(parts) not in (3, 4) or any(not part for part in parts):
        raise ValueError("Hubbard atom entry must be ATOM:ORBITAL:U[:J]")
    target = parts[0]
    if not target.isdigit() or int(target) < 1:
        raise ValueError("Hubbard atom target must be a positive integer")
    return _validate_hubbard_entry(value)


def _validate_axes(value: str) -> str:
    try:
        parse_axes(value)
    except InputError as error:
        raise ValueError(error.message) from error
    return value


def _atom_selector_validator(natoms: int) -> Callable[[str], str]:
    def validate(value: str) -> str:
        try:
            parse_atom_selection(value, natoms)
        except InputError as error:
            raise ValueError(error.message) from error
        return value

    return validate


def _validate_nspin(value: str) -> str:
    if value not in {"1", "2", "4"}:
        raise ValueError("NSPIN must be 1, 2, or 4")
    return value


def _ask_text(
    prompt: str,
    default: str | None = None,
    *,
    allow_empty: bool = False,
    validator: Callable[[str], str] | None = None,
) -> str:
    suffix = f" [{default}]" if default is not None else ""
    required = " (required)" if default is None and not allow_empty else ""
    while True:
        value = _prompt_read(f"{prompt}{required}{suffix}:")
        if not value:
            if default is not None:
                value = default
            elif allow_empty:
                _accept_prompt()
                return ""
            else:
                _prompt_error("Input is required.")
                continue
        if validator is None:
            _accept_prompt()
            return value
        try:
            accepted = validator(value)
        except ValueError as error:
            _prompt_error(str(error))
        else:
            _accept_prompt()
            return accepted


def _ask_optional(prompt: str, default: str | None = None) -> str:
    return _ask_text(prompt, default=default, allow_empty=True)


def _ask_choice(
    prompt: str,
    choices: Sequence[str],
    default: str | None = None,
    *,
    allow_empty: bool = False,
) -> str:
    suffix = f" [{default}]" if default is not None else ""
    options = " ".join(f"{index}={choice}" for index, choice in enumerate(choices, 1))
    required = " (required)" if default is None and not allow_empty else ""
    option_lines = "\n".join(_wrapped_prefixed("  ", options))
    preamble = f"{prompt}{required}{suffix}:\n{option_lines}"
    while True:
        value = _prompt_read(preamble)
        if not value:
            if default is not None:
                _accept_prompt()
                return default
            if allow_empty:
                _accept_prompt()
                return ""
            _prompt_error(f"Choose a number or one of: {', '.join(choices)}")
            continue
        if value.isdigit():
            index = int(value)
            if 1 <= index <= len(choices):
                _accept_prompt()
                return choices[index - 1]
        lowered = value.lower()
        exact = [choice for choice in choices if choice.lower() == lowered]
        if len(exact) == 1:
            _accept_prompt()
            return exact[0]
        prefix = [choice for choice in choices if choice.lower().startswith(lowered)]
        if len(prefix) == 1:
            _accept_prompt()
            return prefix[0]
        if len(prefix) > 1:
            _prompt_error(f"Ambiguous choice {value!r}: {', '.join(prefix)}")
        else:
            _prompt_error(f"Invalid choice. Use a number or one of: {', '.join(choices)}")


def _ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = " [Y/n]" if default else " [y/N]"
    while True:
        value = _prompt_read(f"{prompt}{suffix}:").lower()
        if not value:
            _accept_prompt()
            return default
        if value in {"y", "yes"}:
            _accept_prompt()
            return True
        if value in {"n", "no"}:
            _accept_prompt()
            return False
        _prompt_error("Answer y or n.")


def _ask_list(
    prompt: str,
    current: Sequence[str],
    validator: Callable[[str], str] | None = None,
) -> list[str]:
    default = ",".join(current) if current else None
    while True:
        value = _ask_text(
            f"{prompt} (comma-separated; '-' clears)",
            default=default,
            allow_empty=True,
        )
        if value == "-":
            return []
        entries = [part.strip() for part in value.split(",") if part.strip()]
        if validator is None:
            return entries
        try:
            for entry in entries:
                validator(entry)
        except ValueError as error:
            _prompt_error(str(error))
            continue
        return entries


def _ask_clearable(
    prompt: str,
    current: str | None,
    validator: Callable[[str], str] | None = None,
) -> str | None:
    while True:
        value = _ask_text(
            f"{prompt} ('-' clears; blank keeps)",
            default=current,
            allow_empty=True,
        )
        if value == "-":
            return None
        if not value:
            return None
        if validator is None:
            return value
        try:
            return validator(value)
        except ValueError as error:
            _prompt_error(str(error))


def _short_option_label(label: str) -> str:
    return label.split(" (", 1)[0].strip()


_HINT_FLAG_OPTIONS: dict[str, tuple[str, ...]] = {
    "--dir": ("Run directory",),
    "--config": ("Config file", "Configuration file"),
    "--prefix": ("Prefix override", "Prefix", "Advanced settings"),
    "--outdir": ("Outdir override", "Outdir"),
    "--json": ("JSON output", "JSON"),
    "--file": ("Eigen/bands file", "DOS/PDOS file", "Config file", "Configuration file"),
    "--spin": ("Spin",),
    "--format": ("Format",),
    "--output": ("Output",),
    "-o": ("Output",),
    "--force": ("Overwrite",),
    "--show": ("Show figure",),
    "--repeat": ("Supercell repeats",),
    "--atoms": ("Atoms",),
    "--axes": ("Axes",),
    "--thickness": ("Vacuum thickness",),
    "--axis": ("Vacuum axis",),
    "--from": ("Source config", "Source SCF input"),
    "--task": ("Task", "Target task", "Calculation"),
    "--nbnd": ("NBND",),
    "--structure": ("Structure",),
    "--kpoints": ("K-point",),
    "--replace": ("Replace existing section",),
    "--dry-run": ("Dry run",),
    "--pao": ("PAO settings", "Attach PAO block"),
    "--optics": ("Optics settings",),
    "--optics-file": ("Optics settings",),
    "--cell-dofree": ("Cell degrees", "Advanced settings"),
    "--species": ("Advanced settings",),
    "--pseudo-dir": ("Advanced settings",),
    "--nspin": ("Spin", "Advanced settings"),
    "--lspinorb": ("Advanced settings",),
    "--starting-magnetization": ("Advanced settings",),
    "--spin-angle": ("Advanced settings",),
    "--input-dft": ("Advanced settings",),
    "--xc-backend": ("Advanced settings",),
    "--vdw-correction": ("Advanced settings",),
    "--hubbard": ("Advanced settings",),
    "--hubbard-atom": ("Advanced settings",),
    "--ecut": ("Advanced settings",),
    "--erho": ("Advanced settings",),
    "--fft-grid": ("Advanced settings",),
    "--dftu-formulation": ("Advanced settings",),
    "--dftu-projector": ("Advanced settings",),
    "--v-pairs": ("Advanced settings",),
}

_HINT_KEYWORD_OPTIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("source [out]", ("Source SCF input", "Source config")),
    ("drops source projection", ("Source PAO projection input", "Source SCF input")),
    ("ares.cell", ("Structure",)),
    ("ares.toml", ("Source config", "Config file", "Configuration file", "Target config")),
    ("structure", ("Structure",)),
    ("k-point", ("K-point",)),
    ("kpoint", ("K-point",)),
    ("fragment", ("Fragment",)),
    ("overwrite", ("Overwrite",)),
    ("output", ("Output",)),
    ("run directory", ("Run directory",)),
    ("source config", ("Source config",)),
    ("source scf", ("Source SCF input",)),
    ("target config", ("Target config",)),
    ("task", ("Task", "Calculation")),
    ("calculation", ("Calculation",)),
    ("prefix", ("Prefix override", "Prefix", "Advanced settings")),
    ("outdir", ("Outdir override", "Outdir")),
    ("json", ("JSON output", "JSON")),
    ("spin", ("Spin", "Advanced settings")),
    ("format", ("Format",)),
    ("show figure", ("Show figure",)),
    ("repeat", ("Supercell repeats",)),
    ("atoms", ("Atoms",)),
    ("axes", ("Axes",)),
    ("thickness", ("Vacuum thickness",)),
    ("vacuum axis", ("Vacuum axis",)),
    ("replace", ("Replace existing section",)),
    ("dry run", ("Dry run",)),
    ("calculation = pao", ("Source PAO projection input", "Source config")),
    ("existing pao model", ("Source PAO projection input", "Source config")),
    ("pao", ("PAO settings", "Attach PAO block")),
    ("optics", ("Optics settings",)),
    ("cell degrees", ("Cell degrees", "Advanced settings")),
    ("species", ("Advanced settings",)),
    ("xc-backend", ("Advanced settings",)),
    ("nspin", ("Spin", "Advanced settings")),
    ("hubbard", ("Advanced settings",)),
    ("ecut", ("Advanced settings",)),
    ("fft", ("Advanced settings",)),
    ("pseudo", ("Advanced settings",)),
    ("starting magnetization", ("Advanced settings",)),
    ("spin angle", ("Advanced settings",)),
    ("report", ("Run directory",)),
    ("artifact", ("Run directory",)),
)

_HINT_FILE_OPTIONS = (
    "Eigen/bands file",
    "DOS/PDOS file",
    "Config file",
    "Configuration file",
    "Source config",
    "Structure file",
    "K-points",
    "Fragment file",
)


def _hint_options(screen: _Screen, text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    flags = set(re.findall(r"(?<![\w-])(--[a-z0-9-]+|-[a-zA-Z])(?![\w-])", text.lower()))
    for flag, prefixes in _HINT_FLAG_OPTIONS.items():
        if flag in flags:
            option = screen.option(*prefixes)
            if option is not None and option not in found:
                found.append(option)
    for keyword, prefixes in _HINT_KEYWORD_OPTIONS:
        if keyword in text.lower():
            option = screen.option(*prefixes)
            if option is not None and option not in found:
                found.append(option)
    if found:
        return found
    if "file" in text.lower():
        option = screen.option(*_HINT_FILE_OPTIONS)
        if option is not None:
            return [option]
    return []


def _menu_option_hint(screen: _Screen, hint: str, diagnostics: str) -> str:
    if hint == "choose a different path or pass --force to replace it":
        output = screen.option("Output")
        overwrite = screen.option("Overwrite")
        if output is not None and overwrite is not None:
            return (
                f"choose option {output[0]} ({_short_option_label(output[1])}) "
                f"or option {overwrite[0]} ({_short_option_label(overwrite[1])}), "
                "or pass --force to replace it"
            )
    options = _hint_options(screen, f"{hint}\n{diagnostics}")
    if options:
        choices = " or ".join(
            f"option {number} ({_short_option_label(label)})" for number, label in options
        )
        return f"{hint}; edit {choices}."
    all_options = screen.options()
    if all_options:
        choices = ", ".join(
            f"{number} {_short_option_label(label)}" for number, label in all_options
        )
        return f"{hint}; edit one of: {choices}."
    return hint


def _looks_like_option(token: str) -> bool:
    if token in {"-", "--"} or not token.startswith("-"):
        return False
    return not re.fullmatch(r"-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", token)


def _command_preview(argv: Sequence[str]) -> list[str]:
    tokens = [shlex.quote(str(arg)) for arg in argv]
    if not tokens:
        return [">>> arestools"]
    split = next((index for index, token in enumerate(tokens) if _looks_like_option(token)), None)
    if split is None or split == 0:
        return [f">>> arestools {' '.join(tokens)}"]
    head = tokens[:split]
    rest = tokens[split:]
    groups: list[list[str]] = []
    index = 0
    while index < len(rest):
        group = [rest[index]]
        index += 1
        while index < len(rest) and not _looks_like_option(rest[index]):
            group.append(rest[index])
            index += 1
        groups.append(group)
    lines = [f">>> arestools {' '.join(head)} \\"]
    for position, group in enumerate(groups):
        suffix = " \\" if position < len(groups) - 1 else ""
        lines.append(f"    {' '.join(group)}{suffix}")
    return lines


def _warning_option_hint(screen: _Screen, text: str) -> str:
    lower = text.lower()
    if "source [out]" in lower:
        option = screen.option("Source SCF input", "Source config")
        if option is not None:
            return (
                f"edit option {option[0]} ({_short_option_label(option[1])}) if you need "
                "to change the source; press y to continue without changing it."
            )
    if "drops source projection" in lower:
        option = screen.option("Source PAO projection input", "Source SCF input")
        if option is not None:
            return (
                f"edit option {option[0]} ({_short_option_label(option[1])}) if you need "
                "to change the source; press y to continue with the remaining settings."
            )
    if "no --nbnd" in lower:
        option = screen.option("NBND")
        if option is not None:
            return (
                f"choose option {option[0]} ({_short_option_label(option[1])}) to set it, "
                "or press y to continue without NBND."
            )
    return f"{_menu_option_hint(screen, text, text)} Press y to continue without changing it."


def _emit_command_diagnostics(ctx: MenuContext, code: int, diagnostics: str) -> int:
    color = _COLOR_ERROR if code != 0 else _COLOR_WARNING
    rows = 0
    for line in diagnostics.splitlines():
        if line.startswith("arestools: note: "):
            text = line.removeprefix("arestools: note: ")
            parts = _wrapped_prefixed("*** NOTE ", text, enabled=ctx.screen._ansi)
            text_color = _COLOR_NOTE
        elif line.startswith("Hint:"):
            hint = _menu_option_hint(
                ctx.screen,
                line[len("Hint:") :].strip(),
                diagnostics,
            )
            parts = _wrapped_prefixed("    HINT ", hint, enabled=ctx.screen._ansi)
            text_color = color
        elif code != 0:
            parts = _wrapped_prefixed("!!! ERROR ", line, enabled=ctx.screen._ansi)
            text_color = _COLOR_ERROR
        else:
            parts = _wrapped_prefixed("*** WARNING ", line, enabled=ctx.screen._ansi)
            text_color = _COLOR_WARNING
        for part in parts:
            print(_color_line(part, text_color, sys.stderr), file=sys.stderr)
            rows += _line_rows(part)
    sys.stderr.flush()
    return rows


def _execute(
    ctx: MenuContext,
    argv: Sequence[str],
    *,
    confirm: bool = False,
    preflight: bool = False,
) -> int | None:
    ctx.screen.clear_form()
    ctx.screen.clear_command()
    preflight_warnings: list[str] = []
    preflight_notes: list[str] = []
    if preflight and ctx.preflight is not None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            preflight_code = int(ctx.preflight([*argv, "--dry-run"]))
        preflight_diagnostics = stderr.getvalue()
        if preflight_code != 0:
            command_lines = _command_preview(argv)
            for line in command_lines:
                print(_color_line(line, _COLOR_COMMAND, sys.stdout))
            command_rows = sum(_line_rows(line) for line in command_lines)
            ctx.screen.set_command_lines(command_rows)
            rows = _emit_command_diagnostics(ctx, preflight_code, preflight_diagnostics)
            ctx.screen.set_command_lines(command_rows + rows)
            return preflight_code
        log_prefix = "arestools: warning: "
        preflight_warnings = [
            line for line in preflight_diagnostics.splitlines() if line.startswith(log_prefix)
        ]
        preflight_notes = [
            line
            for line in preflight_diagnostics.splitlines()
            if line.startswith("arestools: note: ")
        ]
    command_lines = _command_preview(argv)
    for line in command_lines:
        print(_color_line(line, _COLOR_COMMAND, sys.stdout))
    command_rows = sum(_line_rows(line) for line in command_lines)
    ctx.screen.set_command_lines(command_rows)
    note_output_lines = 0
    if preflight_notes:
        for line in preflight_notes:
            text = line.removeprefix("arestools: note: ")
            for part in _wrapped_prefixed("*** NOTE ", text, enabled=ctx.screen._ansi):
                print(_color_line(part, _COLOR_NOTE, sys.stderr), file=sys.stderr)
                note_output_lines += _line_rows(part)
        sys.stderr.flush()
        ctx.screen.set_command_lines(command_rows + note_output_lines)
    warning_output_lines = 0
    if preflight_warnings:
        for line in preflight_warnings:
            text = line.removeprefix("arestools: warning: ")
            for part in _wrapped_prefixed("*** WARNING ", line, enabled=ctx.screen._ansi):
                print(_color_line(part, _COLOR_WARNING, sys.stderr), file=sys.stderr)
                warning_output_lines += _line_rows(part)
            hint = _warning_option_hint(ctx.screen, text)
            if hint:
                for part in _wrapped_prefixed("    HINT ", hint, enabled=ctx.screen._ansi):
                    print(_color_line(part, _COLOR_WARNING, sys.stderr), file=sys.stderr)
                    warning_output_lines += _line_rows(part)
        sys.stderr.flush()
        ctx.screen.set_command_lines(command_rows + note_output_lines + warning_output_lines)
    if preflight_warnings or confirm:
        if not _ask_yes_no("Run this command?", default=not preflight_warnings):
            ctx.screen.clear_form()
            ctx.screen.clear_command()
            return None
    if confirm:
        ctx.screen.clear_form()
    stderr = io.StringIO()
    with redirect_stderr(stderr):
        code = int(ctx.execute(argv))
    diagnostics = stderr.getvalue()
    post_lines = diagnostics.splitlines()
    if preflight_warnings or preflight_notes:
        shown = set(preflight_warnings) | set(preflight_notes)
        post_lines = [line for line in post_lines if line not in shown]
    if post_lines:
        rows = _emit_command_diagnostics(ctx, code, "\n".join(post_lines))
        ctx.screen.set_command_lines(command_rows + note_output_lines + warning_output_lines + rows)
    return code


def _execute_and_exit(
    ctx: MenuContext,
    argv: Sequence[str],
    *,
    confirm: bool = False,
    preflight: bool = False,
) -> None:
    code = _execute(ctx, argv, confirm=confirm, preflight=preflight)
    if code == 0:
        raise _MenuQuit


def _run_form(
    ctx: MenuContext,
    *,
    header: Callable[[], Sequence[str]],
    fields: Callable[[], Sequence[_FormField]],
    execute: Callable[[], None],
    run_label: str,
) -> None:
    """Run one persistent setting form; failures stay in the form."""

    screen = ctx.screen
    touched = ctx.field_touched.setdefault(run_label, set())
    token = _ACTIVE_TOUCHED.set(touched)
    screen.set_header(header)
    try:
        while True:
            current = fields()
            lines: list[str] = []
            for index, form_field in enumerate(current, start=1):
                color: str | None = None
                if form_field.warning is not None and form_field.warning():
                    color = _COLOR_WARNING
                elif form_field.required is not None and form_field.required():
                    color = _COLOR_ERROR
                elif form_field.label in touched:
                    color = _COLOR_SUCCESS
                line = f"{index}. {form_field.label}"
                lines.append(_color_line(line, color, sys.stdout) if color else line)
            lines.append(f"{len(current) + 1}. {run_label}")
            lines.append("0. Back")
            lines.append("q. Quit")
            screen.set_menu_options(
                [
                    *((index, field.label) for index, field in enumerate(current, start=1)),
                    (len(current) + 1, run_label),
                ]
            )
            screen.draw(lines, "Select: ")
            choice = screen.read()
            screen.clear()
            if choice in {"q", "quit"}:
                screen.clear_notice()
                raise _MenuQuit
            if choice in {"0", "b"}:
                screen.clear_notice()
                return
            if not choice.isdigit():
                screen.error(f"Invalid selection: {choice!r}")
                continue
            index = int(choice)
            if 1 <= index <= len(current):
                screen.clear_notice()
                selected_field = current[index - 1]
                selected_field.edit(ctx)
                touched.add(selected_field.label)
            elif index == len(current) + 1:
                screen.clear_notice()
                screen.clear_command()
                execute()
            else:
                screen.error(f"Invalid selection: {choice!r}")
    finally:
        _ACTIVE_TOUCHED.reset(token)
        screen.clear_notice()
        screen.clear_header()
        screen.clear()


def _node_lines(node: MenuNode, root: bool) -> list[str]:
    lines = [node.title]
    for index, item in enumerate(node.items, start=1):
        lines.append(f"  {index}. {item.label}")
    lines.append("  0. Exit" if root else "  0. Back")
    lines.append("  q. Quit")
    return lines


def _run_node(node: MenuNode, ctx: MenuContext, *, root: bool = False) -> None:
    while True:
        ctx.screen.set_menu_options(
            [(index, item.label) for index, item in enumerate(node.items, start=1)]
        )
        ctx.screen.draw(_node_lines(node, root), "Select: ")
        choice = ctx.screen.read()
        ctx.screen.clear()
        if choice in {"q", "quit"}:
            ctx.screen.clear_notice()
            raise _MenuQuit
        if choice in {"0", "b"}:
            ctx.screen.clear_notice()
            if root:
                raise _MenuQuit
            return
        if not choice.isdigit():
            ctx.screen.error(f"Invalid selection: {choice!r}")
            continue
        index = int(choice)
        if not 1 <= index <= len(node.items):
            ctx.screen.error(f"Invalid selection: {choice!r}")
            continue
        ctx.screen.clear_notice()
        item = node.items[index - 1]
        if item.node is not None:
            _run_node(item.node, ctx)
        elif item.action is not None:
            header_set = not ctx.screen.has_header()
            if header_set:
                ctx.screen.set_header(lambda title=node.title, label=item.label: [title, label])
            try:
                item.action(ctx)
            finally:
                if header_set:
                    ctx.screen.clear_header()


def _action_help(ctx: MenuContext) -> None:
    _execute(ctx, ["--help"])


def _action_version(ctx: MenuContext) -> None:
    _execute(ctx, ["--version"])


def _sync_prefix(
    draft: BandsExtractDraft | BandsPlotDraft | DosExtractDraft | DosPlotDraft | OtherResultsDraft,
    ctx: MenuContext,
    run_label: str,
) -> None:
    touched = ctx.field_touched.setdefault(run_label, set())
    if draft.prefix and "Prefix override (optional)" in touched:
        draft.prefix_ambiguous = False
        return
    prefix, candidates = detect_data_prefix(
        draft.directory,
        config=draft.config,
        outdir=draft.outdir,
    )
    draft.prefix = prefix
    draft.prefix_ambiguous = bool(candidates)


def _format_number(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _format_vector(value: object) -> str | None:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return None
    return " ".join(_format_number(item) for item in value)


def _source_path_text(path: object) -> str | None:
    if not isinstance(path, Sequence) or isinstance(path, (str, bytes)):
        return None
    nodes: list[str] = []
    for node in path:
        if not isinstance(node, Sequence) or isinstance(node, (str, bytes)):
            return None
        if len(node) == 4:
            label = node[0]
            if not isinstance(label, str) or not label:
                return None
            nodes.append(f"{label}:{','.join(_format_number(value) for value in node[1:])}")
        elif len(node) == 3:
            nodes.append(",".join(_format_number(value) for value in node))
        else:
            return None
    return ";".join(nodes)


def _source_kpoint_draft(document: Mapping[str, object], task: str) -> KPointDraft | None:
    kpoints = document.get("kpoints")
    if not isinstance(kpoints, Mapping):
        return None
    mode = kpoints.get("mode")
    if not isinstance(mode, str) or mode not in KPOINT_MODES:
        return None
    if task == "bands" and mode not in {"line", "explicit"}:
        return None
    draft = KPointDraft()
    draft.reset(mode)
    if mode == "gamma":
        return draft
    if mode == "automatic":
        grid = _format_vector(kpoints.get("grid"))
        if grid is None:
            return None
        draft.grid = grid
        shift = _format_vector(kpoints.get("shift"))
        if shift is not None:
            draft.shift = shift
        return draft
    if mode == "spacing":
        spacing = kpoints.get("spacing")
        if isinstance(spacing, bool) or not isinstance(spacing, (int, float)):
            return None
        draft.spacing = _format_number(float(spacing))
        shift = _format_vector(kpoints.get("shift"))
        if shift is not None:
            draft.shift = shift
        return draft
    if mode == "reduced":
        generators = kpoints.get("generators")
        if (
            not isinstance(generators, Sequence)
            or isinstance(generators, (str, bytes))
            or len(generators) != 3
        ):
            return None
        rows: list[str] = []
        for row in generators:
            if not isinstance(row, Sequence) or isinstance(row, (str, bytes)) or len(row) != 3:
                return None
            rows.append(",".join(_format_number(item) for item in row))
        draft.generators = ";".join(rows)
        shift = _format_vector(kpoints.get("shift"))
        if shift is not None:
            draft.shift = shift
        return draft
    if mode == "explicit":
        return None
    if mode == "line":
        npoints = kpoints.get("npoints")
        path = _source_path_text(kpoints.get("path"))
        if not isinstance(npoints, int) or isinstance(npoints, bool) or path is None:
            return None
        draft.npoints = str(npoints)
        draft.path = path
        return draft
    return None


def _sync_nscf_source(draft: NscfDraft, ctx: MenuContext) -> None:
    touched = ctx.field_touched.setdefault("Create input", set())
    draft.kpoints_warning = (
        draft.task == "bands" and draft.source is not None and "K-points" not in touched
    )
    document: Mapping[str, object] | None = None
    if draft.source:
        try:
            loaded = load_config(Path(draft.source).resolve())
        except AresToolsError:
            loaded = None
        if isinstance(loaded, Mapping):
            document = loaded
    if document is None:
        if "K-points" not in touched:
            draft.kpoints = KPointDraft()
        if "NBND (optional)" not in touched:
            draft.nbnd = None
        return
    if "K-points" not in touched:
        draft.kpoints = _source_kpoint_draft(document, draft.task) or KPointDraft()
    if "NBND (optional)" not in touched:
        system = document.get("system")
        nbnd = system.get("nbnd") if isinstance(system, Mapping) else None
        draft.nbnd = (
            str(nbnd) if isinstance(nbnd, int) and not isinstance(nbnd, bool) and nbnd > 0 else None
        )


def _action_inspect(ctx: MenuContext) -> None:
    draft = ctx.inspect

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)

    def edit_json(_: MenuContext) -> None:
        draft.json_output = _ask_yes_no(
            "JSON output (machine-readable)?", default=draft.json_output
        )

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField("Prefix override (optional)", edit_prefix),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("JSON output (machine-readable)", edit_json),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label="Run inspection",
    )


def _action_bands_extract(ctx: MenuContext) -> None:
    draft = ctx.bands_extract
    run_label = "Extract bands"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_spin(_: MenuContext) -> None:
        draft.spin = _ask_choice("Spin (all/up/down)", ("all", "up", "down"), default=draft.spin)

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/dat/json)",
            ("csv", "tsv", "dat", "json"),
            default=draft.output_format,
        )

    def edit_wide(_: MenuContext) -> None:
        draft.wide = _ask_yes_no("Wide table output?", default=draft.wide)

    def edit_relative(_: MenuContext) -> None:
        draft.relative_to_fermi = _ask_yes_no(
            "Subtract scalar Fermi energy?", default=draft.relative_to_fermi
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable(
            "Output file (blank for stdout or default .dat name)", draft.output
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Spin (all/up/down)", edit_spin),
            _FormField("Format (csv/tsv/dat/json)", edit_format),
            _FormField("Wide table output", edit_wide),
            _FormField("Subtract scalar Fermi energy", edit_relative),
            _FormField("Output file (blank for stdout or default .dat name)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_bands_plot(ctx: MenuContext) -> None:
    draft = ctx.bands_plot
    run_label = "Plot bands"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for bands.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Output image (blank for bands.png)", edit_output),
            _FormField("Overwrite output", edit_force),
            _FormField("Show figure interactively", edit_show),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_dos_extract(ctx: MenuContext, kind: str) -> None:
    draft = ctx.dos_extract_total if kind == "total" else ctx.dos_extract_pdos
    run_label = f"Extract {kind} DOS"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_spin(_: MenuContext) -> None:
        draft.spin = _ask_choice("Spin (all/up/down)", ("all", "up", "down"), default=draft.spin)

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/dat/json)",
            ("csv", "tsv", "dat", "json"),
            default=draft.output_format,
        )

    def edit_wide(_: MenuContext) -> None:
        draft.wide = _ask_yes_no("Wide table output?", default=draft.wide)

    def edit_relative(_: MenuContext) -> None:
        draft.relative_to_fermi = _ask_yes_no(
            "Subtract scalar Fermi energy?", default=draft.relative_to_fermi
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable(
            "Output file (blank for stdout or default .dat name)", draft.output
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    _run_form(
        ctx,
        header=lambda: draft.header_lines(kind),
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Spin (all/up/down)", edit_spin),
            _FormField("Format (csv/tsv/dat/json)", edit_format),
            _FormField("Wide table output", edit_wide),
            _FormField("Subtract scalar Fermi energy", edit_relative),
            _FormField("Output file (blank for stdout or default .dat name)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv(kind)),
        run_label=run_label,
    )


def _action_dos_plot(ctx: MenuContext, kind: str) -> None:
    draft = ctx.dos_plot_total if kind == "total" else ctx.dos_plot_pdos
    run_label = f"Plot {kind} DOS"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for dos.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    _run_form(
        ctx,
        header=lambda: draft.header_lines(kind),
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Output image (blank for dos.png)", edit_output),
            _FormField("Overwrite output", edit_force),
            _FormField("Show figure interactively", edit_show),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv(kind)),
        run_label=run_label,
    )


def _ask_structure_output(source: str, default: str) -> str:
    def validate(value: str) -> str:
        if Path(value).resolve() == Path(source).resolve():
            raise ValueError("output structure must differ from the input structure")
        return value

    return _ask_text("Output structure", default=default, validator=validate)


def _ask_structure_force(default: bool = False) -> bool:
    return _ask_yes_no("Overwrite existing output?", default=default)


def _structure_summary_line(draft: StructureDraft) -> str:
    line = f"  Structure = {draft.summary()}"
    if draft.source:
        return _color_line(line, _COLOR_SUCCESS, sys.stdout)
    return line


def _structure_header_lines(draft: StructureDraft) -> list[str]:
    return [
        "Structure editing",
        "Current settings:",
        _structure_summary_line(draft),
    ]


def _structure_menu_lines(draft: StructureDraft) -> list[str]:
    structure_line = "1. Structure file (ares.cell)"
    if draft.source:
        structure_line = _color_line(structure_line, _COLOR_SUCCESS, sys.stdout)
    return [
        structure_line,
        "2. Supercell (repeat the cell)",
        "3. Fix atoms (constrain selected atoms)",
        "4. Add vacuum layer",
        "5. Center atoms along z",
        "0. Back",
        "q. Quit",
    ]


def _edit_structure_file(ctx: MenuContext) -> None:
    draft = ctx.structure
    draft.source = _ask_text(
        "Structure file (ares.cell)",
        default=draft.current_source(),
        validator=_validate_file,
    )


def _action_structure(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.structure
    screen.set_header(lambda: _structure_header_lines(draft))
    screen.set_parent_options([(1, "Structure file")])
    try:
        while True:
            screen.set_header(lambda: _structure_header_lines(draft))
            screen.set_menu_options(
                [
                    (1, "Structure file"),
                    (2, "Supercell"),
                    (3, "Fix atoms"),
                    (4, "Add vacuum layer"),
                    (5, "Center atoms along z"),
                ]
            )
            screen.draw(_structure_menu_lines(draft), "Select: ")
            choice = screen.read()
            screen.clear()
            if choice in {"q", "quit"}:
                screen.clear_notice()
                raise _MenuQuit
            if choice in {"0", "b"}:
                screen.clear_notice()
                return
            screen.clear_notice()
            if choice == "1":
                _edit_structure_file(ctx)
            elif choice == "2":
                _action_structure_supercell(ctx)
            elif choice == "3":
                _action_structure_fix(ctx)
            elif choice == "4":
                _action_structure_vacuum(ctx)
            elif choice == "5":
                _action_structure_align_z(ctx)
            else:
                screen.error(f"Invalid selection: {choice!r}")
    finally:
        screen.clear_parent_options()
        screen.clear_notice()
        screen.clear_header()
        screen.clear()


def _action_structure_supercell(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.supercell

    def edit_repeat(_: MenuContext) -> None:
        draft.repeat = _ask_text(
            "Supercell repeats (NX NY NZ; e.g. 2 2 1)",
            default=draft.repeat,
            validator=_int_triplet("Supercell repeats", minimum=1),
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 2 (Output structure).",
            )
            return
        argv = [
            "structure",
            "supercell",
            source,
            "-o",
            draft.output,
            "--repeat",
            *draft.repeat.split(),
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Supercell",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Repeat    = {draft.repeat}",
                keys=("Supercell repeats",),
            ),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Supercell repeats (NX NY NZ; e.g. 2 2 1)", edit_repeat),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Run supercell",
    )


def _action_structure_fix(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.fix

    def edit_atoms(_: MenuContext) -> None:
        try:
            structure = read_structure(outer.current_source())
        except AresToolsError as error:
            ctx.screen.error(
                str(error),
                hint="go back and set option 1 (Structure file).",
            )
            return
        draft.atoms = _ask_text(
            "Atoms (1-based; e.g. 1-3,5)",
            default=draft.atoms or None,
            validator=_atom_selector_validator(structure.natoms),
        )

    def edit_axes(_: MenuContext) -> None:
        draft.axes = _ask_text(
            "Axes to fix (x/y/z; e.g. xz)",
            default=draft.axes,
            validator=_validate_axes,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if not draft.atoms:
            ctx.screen.error("Atoms are not set.", hint="choose option 1 (Atoms).")
            return
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 3 (Output structure).",
            )
            return
        argv = [
            "structure",
            "fix",
            source,
            "-o",
            draft.output,
            "--atoms",
            draft.atoms,
            "--axes",
            draft.axes,
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Fix atoms",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Atoms     = {draft.atoms or 'not set (required)'}",
                required=not draft.atoms,
                keys=("Atoms",),
            ),
            _summary_line(f"  Axes      = {draft.axes}", keys=("Axes to fix",)),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Atoms (1-based; e.g. 1-3,5)", edit_atoms, required=lambda: not draft.atoms),
            _FormField("Axes to fix (x/y/z; e.g. xz)", edit_axes),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Fix atoms",
    )


def _action_structure_vacuum(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.vacuum

    def edit_thickness(_: MenuContext) -> None:
        draft.thickness = _ask_text(
            "Vacuum thickness per side (Angstrom; e.g. 15)",
            default=draft.thickness,
            validator=_positive_float("Thickness"),
        )

    def edit_axis(_: MenuContext) -> None:
        draft.axis = _ask_choice(
            "Vacuum axis (a/b/c lattice vector; c is usually vacuum)",
            ("a", "b", "c"),
            default=draft.axis,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 3 (Output structure).",
            )
            return
        argv = [
            "structure",
            "vacuum",
            source,
            "-o",
            draft.output,
            "--thickness",
            draft.thickness,
            "--axis",
            draft.axis,
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Vacuum layer",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Thickness = {draft.thickness}",
                keys=("Vacuum thickness",),
            ),
            _summary_line(f"  Axis      = {draft.axis}", keys=("Vacuum axis",)),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Vacuum thickness per side (Angstrom; e.g. 15)", edit_thickness),
            _FormField("Vacuum axis (a/b/c lattice vector; c is usually vacuum)", edit_axis),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Run vacuum layer",
    )


def _action_structure_align_z(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.center

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 1 (Output structure).",
            )
            return
        argv = ["structure", "align-z", source, "-o", draft.output]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Center along z",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Center along z",
    )


def _action_nscf(ctx: MenuContext) -> None:
    draft = ctx.nscf
    run_label = "Create input"
    _sync_nscf_source(draft, ctx)

    def edit_task(_: MenuContext) -> None:
        draft.task = _ask_choice(
            "Calculation type\n"
            "  nscf: any k-point mode\n"
            "  bands: direct line or explicit k-points\n"
            "  dos/pdos/optics: fixed-potential output tasks from the SCF source",
            NSCF_TASKS,
            default=draft.task,
        )
        _sync_nscf_source(draft, ctx)

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_text(
            "Source SCF input",
            default=draft.source,
            validator=_validate_file,
        )
        _sync_nscf_source(draft, ctx)

    def edit_kpoints(_: MenuContext) -> None:
        _edit_kpoints(draft.kpoints)
        draft.kpoints_warning = False

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output config (default <task>.toml)", draft.output)

    def edit_nbnd(_: MenuContext) -> None:
        draft.nbnd = _ask_clearable(
            "NBND (optional positive integer; blank keeps the source value)",
            draft.nbnd,
            _int_in_range("NBND", 1, 1_000_000),
        )

    def edit_attach_pao(_: MenuContext) -> None:
        draft.attach_pao = _ask_yes_no(
            "Attach PAO projection block to this NSCF input?",
            default=draft.attach_pao,
        )

    def edit_pao(_: MenuContext) -> None:
        _ask_pao_args(draft.pao)

    def edit_optics(_: MenuContext) -> None:
        _ask_optics_args(draft.optics)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def fields() -> list[_FormField]:
        current = [
            _FormField("Calculation (nscf/bands/dos/pdos/optics)", edit_task),
            _FormField("Source SCF input", edit_source, required=lambda: not draft.source),
            _FormField(
                "K-points",
                edit_kpoints,
                required=lambda: draft.task in {"nscf", "bands"} and draft.kpoints.mode is None,
                warning=lambda: draft.kpoints_warning,
            ),
            _FormField("Output config (default <task>.toml)", edit_output),
            _FormField("NBND (optional)", edit_nbnd),
            _FormField("Overwrite output", edit_force),
        ]
        if draft.task == "nscf":
            current.append(_FormField("Attach PAO block (nscf only)", edit_attach_pao))
        if draft.task == "nscf" and draft.attach_pao:
            current.append(_FormField("PAO settings (projection / ACBN0)", edit_pao))
        if draft.task == "optics":
            current.append(
                _FormField("Optics settings (omega_max / npoints / broadening)", edit_optics)
            )
        return current

    def execute() -> None:
        if not draft.source:
            ctx.screen.error(
                "Source SCF input is not set.",
                hint="choose option 2 (Source SCF input).",
            )
            return
        if draft.task in {"nscf", "bands"} and draft.kpoints.mode is None:
            ctx.screen.error(
                "K-points are not set.",
                hint="choose option 3 (K-points).",
            )
            return
        if draft.task == "bands" and draft.kpoints.mode not in {"line", "explicit"}:
            ctx.screen.error(
                "bands needs line or explicit k-points.",
                hint="choose option 3 (K-points) and select line or explicit mode.",
            )
            return
        _execute_and_exit(ctx, draft.argv(), confirm=True, preflight=True)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label=run_label,
    )


def _action_config_check(ctx: MenuContext) -> None:
    draft = ctx.config_check

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_text("Configuration file (ARES TOML)", default=draft.config)

    def edit_json(_: MenuContext) -> None:
        draft.json_output = _ask_yes_no(
            "JSON output (machine-readable)?", default=draft.json_output
        )

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Configuration file (ARES TOML)", edit_config),
            _FormField("JSON output (machine-readable)", edit_json),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label="Check configuration",
    )


def _action_config_apply(ctx: MenuContext) -> None:
    draft = ctx.config_apply

    def edit_target(_: MenuContext) -> None:
        draft.target = _ask_text("Target config (ARES TOML)", default=draft.target)

    def edit_fragment(_: MenuContext) -> None:
        draft.fragment = _ask_clearable(
            "Fragment file (TOML with one top-level section)", draft.fragment
        )

    def edit_replace(_: MenuContext) -> None:
        draft.replace = _ask_yes_no("Replace existing section if present?", default=draft.replace)

    def edit_dry_run(_: MenuContext) -> None:
        draft.dry_run = _ask_yes_no("Dry run (show changes only)?", default=draft.dry_run)

    def execute() -> None:
        if not draft.fragment:
            ctx.screen.error(
                "Fragment file is not set.",
                hint="choose option 2 (Fragment file).",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Target config (ARES TOML)", edit_target),
            _FormField(
                "Fragment file (TOML with one top-level section)",
                edit_fragment,
                required=lambda: not draft.fragment,
            ),
            _FormField("Replace existing section", edit_replace),
            _FormField("Dry run (show changes only)", edit_dry_run),
        ),
        execute=execute,
        run_label="Apply fragment",
    )


def _action_pao_model(ctx: MenuContext, intent: str) -> None:
    draft = ctx.pao_projection if intent == "projection" else ctx.pao_uv

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_text(
            "Source SCF input",
            default=draft.source,
            validator=_validate_file,
        )

    def edit_pao(_: MenuContext) -> None:
        if intent == "projection":
            _ask_pao_projection_args(draft.pao)
        else:
            _ask_pao_model_args(draft.pao)

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_text(
            "Output config",
            default=draft.output_path(intent),
        )

    def edit_nbnd(_: MenuContext) -> None:
        draft.nbnd = _ask_clearable(
            "NBND (optional positive integer; blank keeps the source value)",
            draft.nbnd,
            _int_in_range("NBND", 1, 1_000_000),
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)

    def execute() -> None:
        if not draft.source:
            ctx.screen.error(
                "Source SCF input is not set.",
                hint="choose option 1 (Source SCF input).",
            )
            return
        _execute_and_exit(ctx, draft.argv(intent), confirm=True, preflight=True)

    _run_form(
        ctx,
        header=lambda: draft.header_lines(intent),
        fields=lambda: (
            _FormField("Source SCF input", edit_source, required=lambda: not draft.source),
            _FormField(
                "PAO projection settings" if intent == "projection" else "PAO U/V settings",
                edit_pao,
            ),
            _FormField("Output config", edit_output),
            _FormField("NBND (optional)", edit_nbnd),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label=(
            "Create PAO projection input"
            if intent == "projection"
            else "Create PAO U/V solve input"
        ),
    )


def _action_pao_projection(ctx: MenuContext) -> None:
    _action_pao_model(ctx, "projection")


def _action_pao_uv(ctx: MenuContext) -> None:
    _action_pao_model(ctx, "uv")


def _action_pao_properties(ctx: MenuContext) -> None:
    draft = ctx.pao_properties

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_text(
            "Source PAO projection input",
            default=draft.source,
            validator=_validate_file,
        )

    def edit_tasks(_: MenuContext) -> None:
        task_lines = [
            f"  {index}. {_PAO_PROPERTY_NAME_BY_FIELD[field]}"
            for index, (field, _flag) in enumerate(PAO_PROPERTY_FLAGS, start=1)
        ]
        current = " ".join(
            str(index)
            for index, (field, _flag) in enumerate(PAO_PROPERTY_FLAGS, start=1)
            if field in draft.tasks
        )
        selected = _ask_clearable(
            "ares-pao property tasks\n"
            + "\n".join(task_lines)
            + "\n  Enter numbers or ranges (e.g. 1 2 3 or 2 4-6).",
            current or None,
            _validate_pao_task_numbers,
        )
        if selected is None:
            draft.tasks.clear()
            return
        draft.tasks = {
            PAO_PROPERTY_FLAGS[number - 1][0] for number in _parse_pao_task_numbers(selected)
        }

    def edit_parameters(_: MenuContext) -> None:
        _run_node(_PAO_PARAMETER_MENU, ctx)

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_text(
            "Output config",
            default=draft.output,
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)

    def execute() -> None:
        if not draft.source:
            ctx.screen.error(
                "Source PAO projection input is not set.",
                hint="choose option 1 (Source PAO projection input).",
            )
            return
        if not draft.tasks:
            ctx.screen.error(
                "At least one ares-pao property task is required.",
                hint="choose option 2 (ares-pao property tasks).",
            )
            return
        _execute_and_exit(ctx, draft.argv(), confirm=True, preflight=True)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField(
                "Source PAO projection input", edit_source, required=lambda: not draft.source
            ),
            _FormField("ares-pao property tasks", edit_tasks, required=lambda: not draft.tasks),
            _FormField("Function parameters", edit_parameters),
            _FormField("Output config", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Create PAO properties input",
    )


def _edit_config_task(ctx: MenuContext) -> None:
    ctx.config_init.task = _ask_choice(
        "Task\n"
        "  scf: single-point SCF; relax: atomic positions\n"
        "  vc-relax: cell and atoms; md: molecular dynamics",
        INIT_TASKS,
        default=ctx.config_init.task,
    )


def _edit_config_structure(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.structure = _ask_clearable(
        "Structure file (ares.cell; optional)", draft.structure, _validate_file
    )
    draft.outdir = _ask_clearable("Outdir (ARES output directory; optional)", draft.outdir)


def _edit_kpoints(draft: KPointDraft) -> None:
    mode = _ask_choice(
        "K-point mode\n"
        "  gamma: Gamma only; automatic: regular NX NY NZ grid\n"
        "  spacing: reciprocal-space spacing; reduced: ARES KGEN/KSHIFT\n"
        "  explicit: weighted points file; line: band path",
        KPOINT_MODES,
    )
    draft.reset(mode)
    if mode == "automatic":
        draft.grid = _ask_text(
            "Grid (NX NY NZ; k-point mesh, e.g. 4 4 4)",
            default="4 4 4",
            validator=_int_triplet("Grid", minimum=1),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ; 0 or 1 per direction, e.g. 0 0 0)",
            allow_empty=True,
            validator=_int_triplet("Shift", minimum=0, maximum=1),
        )
    elif mode == "spacing":
        draft.spacing = _ask_text(
            "Spacing\n  reciprocal-space spacing in 1/Angstrom; e.g. 0.2",
            default="0.2",
            validator=_positive_float("Spacing"),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ; 0 or 1 per direction, e.g. 0 0 0)",
            allow_empty=True,
            validator=_float_triplet("Shift"),
        )
    elif mode == "reduced":
        draft.generators = _ask_text(
            "Generators (a;b;c rows, semicolon-separated)\n"
            "  example: 0,0,0.125;0.125,0,0.125;0.125,0.125,0",
            validator=_validate_generators,
        )
        draft.shift = _ask_optional("Shift (SX SY SZ; 0 or 1 per direction)")
    elif mode == "explicit":
        draft.points = _ask_text(
            "Points file (each line: fractional kx ky kz weight)",
            validator=_validate_file,
        )
    elif mode == "line":
        draft.npoints = _ask_text(
            "Points per segment (k points between path nodes)",
            default="20",
            validator=_positive_int("npoints"),
        )
        source = _ask_choice(
            "Path source\n"
            "  text: enter labeled nodes here\n"
            "  file: read nodes from a file\n"
            "  auto: ASE default high-symmetry path",
            ("text", "file", "auto"),
            default="text",
        )
        if source == "text":
            draft.path = _ask_text(
                "Path text (e.g. G:0,0,0;X:0.5,0,0;M:0.5,0.5,0)",
                validator=_validate_manual_path,
            )
        elif source == "file":
            draft.path_file = _ask_text(
                "Path file (one node per line, e.g. X:0.5,0,0)",
                validator=_validate_file,
            )
        else:
            draft.auto_path = True
            draft.pbc = _ask_text(
                "PBC (periodic boundary conditions; PX PY PZ)\n"
                "  1=periodic, 0=isolated; at least one direction must be 1\n"
                "  examples:\n"
                "    3D: 1 1 1\n"
                "    2D sheet: 1 1 0\n"
                "    1D chain: 1 0 0\n"
                "  Enter PX PY PZ",
                default="1 1 1",
                validator=_int_triplet("PBC", minimum=0, maximum=1),
            )


def _edit_config_kpoints(ctx: MenuContext) -> None:
    _edit_kpoints(ctx.config_init.kpoints)


def _edit_config_advanced_spin(ctx: MenuContext) -> None:
    draft = ctx.config_init
    nspin = _ask_clearable(
        "NSPIN\n  1=non-spin, 2=collinear spin, 4=noncollinear/SOC",
        draft.nspin,
        _validate_nspin,
    )
    draft.nspin = nspin
    draft.lspinorb = _ask_yes_no("Enable LSPINORB (spin-orbit coupling)?", default=draft.lspinorb)
    draft.starting_magnetization = _ask_list(
        "Starting magnetization entries\n  LABEL:VALUE; e.g. Si:1.0",
        draft.starting_magnetization,
        _validate_magnetization_entry,
    )
    draft.spin_angle = _ask_list(
        "Spin angle entries\n  LABEL:THETA:PHI; e.g. Si:0.0:0.0",
        draft.spin_angle,
        _validate_spin_angle_entry,
    )


def _edit_config_advanced_xc(ctx: MenuContext) -> None:
    draft = ctx.config_init
    chosen = _ask_choice(
        "Functional / hybrid functional (INPUT_DFT)",
        ("default", *vocabulary.INPUT_DFT_NAMES),
        default=draft.input_dft,
        allow_empty=True,
    )
    draft.input_dft = None if chosen in {"", "default"} else chosen
    draft.xc_backend = (
        _ask_choice(
            "XC backend (builtin or libxc)",
            INIT_XC_BACKENDS,
            default=draft.xc_backend,
            allow_empty=True,
        )
        or None
    )


def _edit_config_advanced_vdw(ctx: MenuContext) -> None:
    draft = ctx.config_init
    current = draft.vdw_correction or "none"
    draft.vdw_correction = _ask_choice(
        "vdW correction (none/d3/d3m)",
        INIT_VDW_RECIPES,
        default=current,
    )
    if draft.vdw_correction == "none":
        draft.vdw_correction = None


def _edit_config_advanced_dftu(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.hubbard = _ask_list(
        "Hubbard entries\n  TARGET:ORBITAL:U[:J]; e.g. Si:3d:4.0",
        draft.hubbard,
        _validate_hubbard_entry,
    )
    draft.hubbard_atom = _ask_list(
        "Hubbard atom entries\n  ATOM:ORBITAL:U[:J]; e.g. 1:3d:4.0",
        draft.hubbard_atom,
        _validate_atom_hubbard_entry,
    )
    draft.dftu_formulation = (
        _ask_choice(
            "DFT+U formulation (U correction form)",
            INIT_DFTU_FORMULATIONS,
            default=draft.dftu_formulation,
            allow_empty=True,
        )
        or None
    )
    draft.dftu_projector = (
        _ask_choice(
            "DFT+U projector (projector type)",
            INIT_DFTU_PROJECTORS,
            default=draft.dftu_projector,
            allow_empty=True,
        )
        or None
    )
    draft.v_pairs = _ask_clearable("V-pairs file (optional)", draft.v_pairs, _validate_file)


def _edit_config_advanced_cutoff(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.ecut = _ask_clearable(
        "ECUT (plane-wave cutoff in Ha; e.g. 50)", draft.ecut, _nonnegative_float("ECUT")
    )
    draft.erho = _ask_clearable(
        "ERHO (density cutoff in Ha; e.g. 200)", draft.erho, _nonnegative_float("ERHO")
    )
    draft.fft_grid = _ask_clearable(
        "FFT grid (N1 N2 N3; e.g. 36 36 36)", draft.fft_grid, _int_triplet("FFT grid", minimum=1)
    )


def _edit_config_advanced_species(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.species = _ask_list(
        "Species entries\n  LABEL:PSEUDO; e.g. Si:Si.upf", draft.species, _validate_species_entry
    )
    pseudo_dir = _ask_clearable("Pseudo directory (UPF folder)", draft.pseudo_dir)
    draft.pseudo_dir = pseudo_dir or "."


def _edit_config_advanced_prefix(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.prefix = _ask_clearable("Prefix (output file prefix; e.g. Si2O2)", draft.prefix)


def _edit_config_cell_dofree(ctx: MenuContext) -> None:
    draft = ctx.config_init
    if draft.task != "vc-relax":
        ctx.screen.error(
            f"Cell constraints are only used by vc-relax; current task is {draft.task!r}.",
            hint="go back and set option 1 (Task) to vc-relax.",
        )
        return
    draft.cell_dofree = _ask_choice(
        "Cell degrees of freedom",
        INIT_CELL_DOFREE,
        default=draft.cell_dofree,
    )


def _config_init_header_lines(draft: ConfigInitDraft) -> list[str]:
    structure_display = draft.structure or (
        "final cell in outdir (default)" if draft.outdir else "ares.cell (default)"
    )
    outdir_display = draft.outdir or "out (default)"
    kpoints_display = draft.kpoints.summary()
    if draft.kpoints.mode is None:
        kpoints_display = "not set (required)"
    return [
        "SCF/relax input generation",
        "Current settings:",
        _summary_line(f"  Task      = {draft.task}", keys=("task",)),
        _summary_line(f"  Structure = {structure_display}", keys=("structure",)),
        _summary_line(f"  Outdir    = {outdir_display}", keys=("structure",)),
        _summary_line(
            f"  K-points  = {kpoints_display}",
            required=draft.kpoints.mode is None,
            keys=("kpoints",),
        ),
        _summary_line(f"  Advanced  = {draft.advanced_summary()}", keys=("advanced",)),
        _summary_line(f"  Output    = {draft.resolved_output()}", keys=("output",)),
        _summary_line(
            f"  Overwrite = {'yes' if draft.force else 'no'}",
            keys=("overwrite",),
        ),
    ]


def _config_init_lines(draft: ConfigInitDraft, touched: set[str]) -> list[str]:
    def colored(text: str, key: str) -> str:
        return _color_line(text, _COLOR_SUCCESS, sys.stdout) if key in touched else text

    kpoints_line = "3. K-points" + (
        f" ({draft.kpoints.mode})" if draft.kpoints.mode is not None else " (required)"
    )
    if draft.kpoints.mode is None:
        kpoints_line = _color_line(kpoints_line, _COLOR_ERROR, sys.stdout)
    elif "kpoints" in touched:
        kpoints_line = _color_line(kpoints_line, _COLOR_SUCCESS, sys.stdout)
    return [
        colored("1. Task (scf/relax/vc-relax/md)", "task"),
        colored("2. Structure / output directory", "structure"),
        kpoints_line,
        colored("4. Advanced settings (spin, XC, cutoffs, ...)", "advanced"),
        colored("5. Output path", "output"),
        colored(
            f"6. Overwrite output ({'yes' if draft.force else 'no'})",
            "overwrite",
        ),
        "7. Generate input file and exit",
        "0. Back",
        "q. Quit",
    ]


def _action_config_init(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.config_init
    touched = ctx.field_touched.setdefault("SCF/relax input generation", set())
    token = _ACTIVE_TOUCHED.set(touched)
    screen.set_header(lambda: _config_init_header_lines(draft))
    try:
        while True:
            lines = _config_init_lines(draft, touched)
            screen.set_menu_options(
                [
                    (1, "Task"),
                    (2, "Structure / output directory"),
                    (3, "K-points"),
                    (4, "Advanced settings"),
                    (5, "Output path"),
                    (6, "Overwrite output"),
                    (7, "Generate input file and exit"),
                ]
            )
            screen.draw(lines, "Select: ")
            choice = screen.read()
            screen.clear()
            if choice in {"q", "quit"}:
                screen.clear_notice()
                raise _MenuQuit
            if choice in {"0", "b"}:
                screen.clear_notice()
                return
            screen.clear_notice()
            if choice == "1":
                _edit_config_task(ctx)
                touched.add("task")
            elif choice == "2":
                _edit_config_structure(ctx)
                touched.add("structure")
            elif choice == "3":
                _edit_config_kpoints(ctx)
                touched.add("kpoints")
            elif choice == "4":
                _run_node(_ADVANCED_INIT_MENU, ctx)
                touched.add("advanced")
            elif choice == "5":
                draft.output = _ask_text("Output config", default=draft.resolved_output())
                touched.add("output")
            elif choice == "6":
                draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)
                touched.add("overwrite")
            elif choice == "7":
                screen.clear_command()
                if draft.kpoints.mode is None:
                    screen.error(
                        "K-points are not set.",
                        hint="choose option 3 (K-points).",
                    )
                    continue
                _execute_and_exit(ctx, draft.to_argv(), confirm=True)
            else:
                screen.error(f"Invalid selection: {choice!r}")
    finally:
        _ACTIVE_TOUCHED.reset(token)
        screen.clear_notice()
        screen.clear_header()
        screen.clear()


def _action_dos_extract_total(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "total")


def _action_dos_extract_pdos(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "pdos")


def _action_dos_plot_total(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "total")


def _action_dos_plot_pdos(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "pdos")


def _other_kind_choices(family: str, action: str) -> tuple[str, ...]:
    if family == "pao":
        return tuple(PAO_KIND_ARTIFACTS) if action == "extract" else PAO_PLOT_KINDS
    if family == "epc":
        return tuple(EPC_KIND_ARTIFACTS) if action == "extract" else EPC_PLOT_KINDS
    return ()


def _action_other_results(
    ctx: MenuContext,
    draft: OtherResultsDraft,
    run_label: str,
) -> None:
    sync_prefix = draft.family in {"optics", "pao"}

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Result directory", default=draft.directory)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if sync_prefix and not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Result file (optional; blank uses directory lookup)", draft.source_file
        )

    def edit_kind(_: MenuContext) -> None:
        choices = _other_kind_choices(draft.family, draft.action)
        draft.kind = _ask_choice(
            "Result kind",
            choices,
            default=draft.kind if draft.kind in choices else choices[0],
        )

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/json)",
            ("csv", "tsv", "json"),
            default=draft.output_format,
        )

    def edit_component(_: MenuContext) -> None:
        draft.component = _ask_choice(
            "Component (all/xx/yy/zz/xy/xz/yz)",
            ("all", *OPTICS_COMPONENTS),
            default=draft.component,
        )

    def edit_part(_: MenuContext) -> None:
        draft.part = _ask_choice(
            "Part (real/imag/both)",
            ("real", "imag", "both"),
            default=draft.part,
        )

    def edit_output(_: MenuContext) -> None:
        if draft.action == "extract":
            prompt = "Output file (blank for stdout)"
        else:
            prompt = "Output image (blank for default name)"
        draft.output = _ask_clearable(prompt, draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    def fields() -> tuple[_FormField, ...]:
        items: list[_FormField] = [
            _FormField("Result directory", edit_directory),
        ]
        if sync_prefix:
            items.extend(
                [
                    _FormField("Config file (optional; default ares.toml)", edit_config),
                    _FormField(
                        "Prefix override (optional)",
                        edit_prefix,
                        required=lambda: draft.prefix_ambiguous,
                    ),
                    _FormField("Outdir override (optional)", edit_outdir),
                ]
            )
        items.append(_FormField("Result file (optional; blank uses directory lookup)", edit_file))
        if _other_kind_choices(draft.family, draft.action):
            items.append(_FormField("Result kind", edit_kind))
        if draft.action == "extract":
            items.append(_FormField("Format (csv/tsv/json)", edit_format))
        elif sync_prefix:
            items.extend(
                [
                    _FormField("Component (all/xx/yy/zz/xy/xz/yz)", edit_component),
                    _FormField("Part (real/imag/both)", edit_part),
                ]
            )
        if draft.action == "extract":
            items.append(_FormField("Output file (blank for stdout)", edit_output))
        else:
            items.append(_FormField("Output image (blank for default name)", edit_output))
        items.append(_FormField("Overwrite output", edit_force))
        if draft.action == "plot":
            items.append(_FormField("Show figure", edit_show))
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_epc_input(ctx: MenuContext) -> None:
    draft = ctx.epc_input

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_clearable("Source ARES TOML (structFile)", draft.source)

    def edit_calc_type(_: MenuContext) -> None:
        draft.calc_type = _ask_choice(
            "Calculation",
            EPC_CALC_TYPES,
            default=draft.calc_type,
        )
        if draft.calc_method not in EPC_METHODS[draft.calc_type]:
            draft.calc_method = default_epc_method(draft.calc_type)

    def edit_method(_: MenuContext) -> None:
        choices = EPC_METHODS[draft.calc_type]
        draft.calc_method = _ask_choice(
            "Method",
            choices,
            default=(
                draft.calc_method
                if draft.calc_method in choices
                else default_epc_method(draft.calc_type)
            ),
        )

    def edit_run(_: MenuContext) -> None:
        draft.calc_run = _ask_choice(
            "Run stage",
            EPC_CALC_RUNS,
            default=draft.calc_run,
        )

    def edit_q_mesh(_: MenuContext) -> None:
        draft.q_mesh = _ask_clearable("q mesh (NX NY NZ)", draft.q_mesh)

    def edit_k_mesh(_: MenuContext) -> None:
        draft.k_mesh = _ask_clearable("k mesh (NX NY NZ)", draft.k_mesh)

    def edit_super_matrix(_: MenuContext) -> None:
        draft.super_matrix = _ask_clearable("SuperMatrix (9 integers)", draft.super_matrix)

    def edit_extra(_: MenuContext) -> None:
        draft.extra = _ask_clearable("Extra settings (key=value; ...)", draft.extra)

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output config (blank for default)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)

    def fields() -> tuple[_FormField, ...]:
        items: list[_FormField] = []
        if draft.calc_type != "superconductor":
            items.append(
                _FormField(
                    "Source ARES TOML (structFile)",
                    edit_source,
                    required=lambda: not draft.source,
                )
            )
        items.append(_FormField("Calculation", edit_calc_type))
        items.append(_FormField("Method", edit_method))
        if draft.calc_type != "superconductor":
            items.append(_FormField("Run stage", edit_run))
            if draft.calc_method == "diagonal":
                items.append(
                    _FormField(
                        "SuperMatrix (9 integers)",
                        edit_super_matrix,
                        required=lambda: not draft.super_matrix,
                    )
                )
            else:
                items.append(
                    _FormField(
                        "q mesh (NX NY NZ)",
                        edit_q_mesh,
                        required=lambda: not draft.q_mesh,
                    )
                )
            if draft.calc_type == "elph":
                items.append(_FormField("k mesh (NX NY NZ)", edit_k_mesh))
        items.extend(
            [
                _FormField("Extra settings (key=value; ...)", edit_extra),
                _FormField("Output config", edit_output),
                _FormField("Overwrite output", edit_force),
            ]
        )
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=lambda: _execute_and_exit(ctx, draft.argv(), confirm=True, preflight=True),
        run_label="ARES-EPC input generation",
    )


def _action_optics_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_optics_extract, "Optics extract")


def _action_optics_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_optics_plot, "Optics plot")


def _action_pao_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_pao_extract, "PAO extract")


def _action_pao_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_pao_plot, "PAO plot")


def _action_epc_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_epc_extract, "EPC extract")


def _action_epc_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_epc_plot, "EPC plot")


BANDS_MENU = MenuNode(
    "Bands extraction / plotting",
    (
        MenuItem("Extract bands/eigenvalues", action=_action_bands_extract),
        MenuItem("Plot bands", action=_action_bands_plot),
    ),
)

DOS_MENU = MenuNode(
    "DOS/PDOS extraction / plotting",
    (
        MenuItem("Extract total DOS", action=_action_dos_extract_total),
        MenuItem("Extract PDOS", action=_action_dos_extract_pdos),
        MenuItem("Plot total DOS", action=_action_dos_plot_total),
        MenuItem("Plot PDOS", action=_action_dos_plot_pdos),
    ),
)

_ADVANCED_INIT_MENU = MenuNode(
    "SCF/relax input generation > Advanced",
    (
        MenuItem("Spin and SOC (magnetism, spin-orbit)", action=_edit_config_advanced_spin),
        MenuItem("XC and hybrid functional", action=_edit_config_advanced_xc),
        MenuItem("vdW correction", action=_edit_config_advanced_vdw),
        MenuItem("DFT+U and V corrections", action=_edit_config_advanced_dftu),
        MenuItem("Cutoff and FFT grid", action=_edit_config_advanced_cutoff),
        MenuItem("Cell constraints (vc-relax only)", action=_edit_config_cell_dofree),
        MenuItem(
            "Species mapping and pseudopotential directory", action=_edit_config_advanced_species
        ),
        MenuItem("Output prefix", action=_edit_config_advanced_prefix),
    ),
)

CONFIGURATION_MENU = MenuNode(
    "Configuration check / apply",
    (
        MenuItem("Check configuration", action=_action_config_check),
        MenuItem("Apply section fragment", action=_action_config_apply),
    ),
)

PAO_MENU = MenuNode(
    "PAO input generation (ares-pao)",
    (
        MenuItem("Generate PAO projection input", action=_action_pao_projection),
        MenuItem("Generate PAO U/V solve input", action=_action_pao_uv),
        MenuItem("Generate PAO properties input", action=_action_pao_properties),
    ),
)

OPTICS_MENU = MenuNode(
    "Optics extraction / plotting",
    (
        MenuItem("Optics extraction", action=_action_optics_extract),
        MenuItem("Optics plot", action=_action_optics_plot),
    ),
)

NSCF_MENU = MenuNode(
    "NSCF / PAO input generation",
    (
        MenuItem(
            "Fixed-potential input (NSCF/bands/DOS/PDOS/optics)",
            action=_action_nscf,
        ),
        MenuItem("PAO input generation (ares-pao)", node=PAO_MENU),
    ),
)

PAO_RESULTS_MENU = MenuNode(
    "PAO results extraction / plotting",
    (
        MenuItem("PAO result extraction", action=_action_pao_extract),
        MenuItem("PAO result plot", action=_action_pao_plot),
    ),
)

OTHER_RESULTS_MENU = MenuNode(
    "ARES-EPC results",
    (
        MenuItem("EPC result extraction", action=_action_epc_extract),
        MenuItem("EPC result plot", action=_action_epc_plot),
    ),
)

TOP_MENU = MenuNode(
    "arestools menu",
    (
        MenuItem("SCF/relax input generation", action=_action_config_init),
        MenuItem("NSCF / PAO input generation", node=NSCF_MENU),
        MenuItem("Structure editing", action=_action_structure),
        MenuItem("Run inspection", action=_action_inspect),
        MenuItem("Bands extraction / plotting", node=BANDS_MENU),
        MenuItem("DOS/PDOS extraction / plotting", node=DOS_MENU),
        MenuItem("PAO results extraction / plotting", node=PAO_RESULTS_MENU),
        MenuItem("Optics extraction / plotting", node=OPTICS_MENU),
        MenuItem("Configuration check / apply", node=CONFIGURATION_MENU),
        MenuItem("ARES-EPC input generation", action=_action_epc_input),
        MenuItem("Help", action=_action_help),
        MenuItem("Version", action=_action_version),
        MenuItem("ARES-EPC results", node=OTHER_RESULTS_MENU),
    ),
)


def run(
    execute: Callable[[Sequence[str]], int],
    *,
    preflight: Callable[[Sequence[str]], int] | None = None,
) -> int:
    """Run the menu until exit; every action calls the same CLI entry point."""
    ctx = MenuContext(execute=execute, preflight=preflight)
    token = _ACTIVE_SCREEN.set(ctx.screen)
    try:
        _run_node(TOP_MENU, ctx, root=True)
    except _MenuQuit:
        ctx.screen.clear()
        return EXIT_OK
    finally:
        _ACTIVE_SCREEN.reset(token)
    return EXIT_OK
