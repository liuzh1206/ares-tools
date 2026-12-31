"""Menu draft state objects."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from ares_tools.ares.config import (
    OPTICS_BROADENING_DEFAULT,
    OPTICS_NPOINTS_DEFAULT,
    OPTICS_OMEGA_MAX_DEFAULT,
)
from ares_tools.ares.epc import (
    default_epc_output,
)
from ares_tools.ares.pao import PAO_PROPERTY_FLAGS

from .formatting import _summary_line
from .pao_specs import _pao_parameter_argv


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


_NUMBER_RANGE = re.compile(r"^(\d+)(?:-(\d+))?$")


def _parse_number_selection(
    value: str,
    count: int,
    *,
    label: str,
) -> tuple[int, ...]:
    numbers: set[int] = set()
    for raw in value.replace(",", " ").split():
        match = _NUMBER_RANGE.fullmatch(raw)
        if match is None:
            raise ValueError(f"invalid {label} or range {raw!r}")
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end > count or start > end:
            raise ValueError(f"{label}s must be in 1..{count} and ranges must ascend")
        numbers.update(range(start, end + 1))
    return tuple(sorted(numbers))


def _parse_pao_task_numbers(value: str) -> tuple[int, ...]:
    return _parse_number_selection(
        value,
        len(PAO_PROPERTY_FLAGS),
        label="task number",
    )


def _validate_pao_task_numbers(value: str) -> str:
    numbers = _parse_pao_task_numbers(value)
    if not numbers:
        raise ValueError("choose at least one ares-pao property task")
    return " ".join(str(number) for number in numbers)


def _compress_numbers(numbers: Sequence[int]) -> str:
    ordered = sorted(set(numbers))
    if not ordered:
        return ""
    parts: list[str] = []
    start = previous = ordered[0]
    for number in ordered[1:]:
        if number == previous + 1:
            previous = number
            continue
        parts.append(_number_range(start, previous))
        start = previous = number
    parts.append(_number_range(start, previous))
    return ",".join(parts)


def _number_range(start: int, end: int) -> str:
    return str(start) if start == end else f"{start}-{end}"


def _format_kind_selection(kinds: Sequence[str], available: Sequence[str]) -> str:
    numbers = [available.index(kind) + 1 for kind in kinds if kind in available]
    return _compress_numbers(numbers)


def _parse_kind_selection(value: str, available: Sequence[str]) -> tuple[str, ...]:
    chosen: set[str] = set()
    for raw in value.replace(",", " ").split():
        match = _NUMBER_RANGE.fullmatch(raw)
        if match is not None:
            start = int(match.group(1))
            end = int(match.group(2) or start)
            if start < 1 or end > len(available) or start > end:
                raise ValueError(
                    f"result kind numbers must be in 1..{len(available)} and ranges must ascend"
                )
            chosen.update(available[start - 1 : end])
            continue
        lowered = raw.lower()
        exact = [kind for kind in available if kind.lower() == lowered]
        if len(exact) == 1:
            chosen.add(exact[0])
            continue
        prefix = [kind for kind in available if kind.lower().startswith(lowered)]
        if len(prefix) == 1:
            chosen.add(prefix[0])
            continue
        if len(prefix) > 1:
            raise ValueError(f"ambiguous result kind {raw!r}: {', '.join(prefix)}")
        raise ValueError(
            f"invalid result kind {raw!r}; use a number/range or one of: " + ", ".join(available)
        )
    return tuple(kind for kind in available if kind in chosen)


def _input_state_lines(
    summary: str | None,
    note: str | None,
    *,
    keys: Sequence[str],
) -> list[str]:
    lines: list[str] = []
    if summary:
        lines.append(_summary_line(f"  Input     = {summary}", keys=keys))
    if note:
        lines.append(_summary_line(f"  Input note = {note}", required=True, keys=keys))
    return lines


@dataclass
class PaoPropertyDraft:
    """Persistent source/property/output settings for the ares-pao form."""

    source: str | None = None
    source_summary: str | None = None
    source_error: str | None = None
    source_pao_summary: str | None = None
    source_line_kpoints: bool = False
    tasks: set[str] = field(default_factory=set)
    parameters: dict[str, str] = field(default_factory=dict)
    kpoints: KPointDraft = field(default_factory=KPointDraft)
    output: str = "pao_properties.toml"
    force: bool = False

    def argv(self) -> list[str]:
        argv = ["pao", "properties", "--from", self.source or "", "-o", self.output]
        for field_name, flag in PAO_PROPERTY_FLAGS:
            if field_name in self.tasks:
                argv.append(flag)
        if "pao_bands" in self.tasks and self.kpoints.mode is not None:
            argv += self.kpoints.argv()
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
        kpoints_display = (
            self.kpoints.summary()
            if self.kpoints.mode is not None
            else "source/snapshot line path"
            if self.source_line_kpoints
            else "not set (required)"
        )
        return [
            "PAO properties input (ares-pao)",
            "Current settings:",
            _summary_line(
                f"  Source    = {self.source or 'not set (required)'}",
                required=not self.source,
                keys=("Source PAO projection input",),
            ),
            *_input_state_lines(
                self.source_summary,
                self.source_error,
                keys=("Source PAO projection input",),
            ),
            *(
                [
                    _summary_line(
                        f"  PAO model  = {self.source_pao_summary}",
                        keys=("Source PAO projection input",),
                    )
                ]
                if self.source_pao_summary
                else []
            ),
            _summary_line(
                f"  Tasks     = {', '.join(enabled) or '(none)'}",
                required=not self.tasks,
                keys=("ares-pao property tasks",),
            ),
            *(
                [
                    _summary_line(
                        f"  K-points  = {kpoints_display}",
                        required=self.kpoints.mode is None and not self.source_line_kpoints,
                        keys=("Band k-points",),
                    )
                ]
                if "pao_bands" in self.tasks
                else []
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
    source_summary: str | None = None
    source_error: str | None = None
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
            *_input_state_lines(
                self.source_summary,
                self.source_error,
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
    source_summary: str | None = None
    source_error: str | None = None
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
            *_input_state_lines(
                self.source_summary,
                self.source_error,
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
    config_outdir: str | None = None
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
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(f"  Prefix override = {self.prefix or '-'}", keys=("Prefix override",)),
            _summary_line(
                f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                keys=("Outdir override",) if self.outdir is not None else (),
            ),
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
    config_outdir: str | None = None
    source_file: str | None = None
    kinds: tuple[str, ...] = ()
    available: tuple[str, ...] = ()
    input_derived: bool = False
    input_summary: str | None = None
    input_note: str | None = None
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
        for kind in self.kinds:
            argv += ["--kind", kind]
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
        default_output = (
            "default files in current directory"
            if len(self.kinds) > 1
            else _default_dat_output(self.output_format)
        )
        kinds = ", ".join(self.kinds) if self.kinds else "auto"
        lines = [
            "Bands extraction",
            "Current settings:",
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix override = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(
                f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                keys=("Outdir override",) if self.outdir is not None else (),
            ),
            *_input_state_lines(
                self.input_summary,
                self.input_note,
                keys=("Config file",),
            ),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("Eigen/bands file",)),
            _summary_line(f"  Kinds     = {kinds}", keys=("Result kinds",)),
            _summary_line(f"  Spin      = {self.spin}", keys=("Spin",)),
            _summary_line(f"  Format    = {self.output_format}", keys=("Format",)),
            _summary_line(
                f"  Wide      = {'yes' if self.wide else 'no'}",
                keys=("Wide table output",),
            ),
            _summary_line(
                f"  Fermi     = {'relative' if self.relative_to_fermi else 'absolute'}",
                keys=("Subtract scalar Fermi energy",),
            ),
            _summary_line(
                f"  Output    = {self.output or default_output}",
                keys=("Output file",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]
        return lines


@dataclass
class BandsPlotDraft:
    """Persistent settings for the bands-plot menu form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    config_outdir: str | None = None
    source_file: str | None = None
    kinds: tuple[str, ...] = ()
    available: tuple[str, ...] = ()
    input_derived: bool = False
    input_summary: str | None = None
    input_note: str | None = None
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
        for kind in self.kinds:
            argv += ["--kind", kind]
        if self.output:
            argv += ["-o", self.output]
        if self.force:
            argv.append("--force")
        if self.show:
            argv.append("--show")
        return argv

    def header_lines(self) -> list[str]:
        default_output = (
            "default names in current directory" if len(self.kinds) > 1 else "bands.png (default)"
        )
        kinds = ", ".join(self.kinds) if self.kinds else "auto"
        lines = [
            "Bands plot",
            "Current settings:",
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix override = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(
                f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                keys=("Outdir override",) if self.outdir is not None else (),
            ),
            *_input_state_lines(
                self.input_summary,
                self.input_note,
                keys=("Config file",),
            ),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("Eigen/bands file",)),
            _summary_line(f"  Kinds     = {kinds}", keys=("Result kinds",)),
            _summary_line(
                f"  Output    = {self.output or default_output}",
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
        return lines


@dataclass
class DosExtractDraft:
    """Persistent settings for a DOS or PDOS extraction form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    config_outdir: str | None = None
    source_file: str | None = None
    kinds: tuple[str, ...] = ("total",)
    available: tuple[str, ...] = ()
    input_derived: bool = False
    input_summary: str | None = None
    input_note: str | None = None
    spin: str = "all"
    output_format: str = "csv"
    wide: bool = False
    relative_to_fermi: bool = False
    output: str | None = None
    force: bool = False
    prefix_ambiguous: bool = False

    def argv(self) -> list[str]:
        argv = ["dos", "extract", "--dir", self.directory]
        for kind in self.kinds:
            argv += ["--kind", kind]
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
        default_output = (
            "default files in current directory"
            if len(self.kinds) > 1
            else _default_dat_output(self.output_format)
        )
        kinds = ", ".join(self.kinds) or "-"
        lines = [
            "DOS extraction",
            "Current settings:",
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix override = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(
                f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                keys=("Outdir override",) if self.outdir is not None else (),
            ),
            *_input_state_lines(
                self.input_summary,
                self.input_note,
                keys=("Config file",),
            ),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("DOS/PDOS file",)),
            _summary_line(
                f"  Kinds     = {kinds}",
                required=not self.kinds,
                keys=("Result kinds",),
            ),
            _summary_line(f"  Spin      = {self.spin}", keys=("Spin",)),
            _summary_line(f"  Format    = {self.output_format}", keys=("Format",)),
            _summary_line(
                f"  Wide      = {'yes' if self.wide else 'no'}",
                keys=("Wide table output",),
            ),
            _summary_line(
                f"  Fermi     = {'relative' if self.relative_to_fermi else 'absolute'}",
                keys=("Subtract scalar Fermi energy",),
            ),
            _summary_line(
                f"  Output    = {self.output or default_output}",
                keys=("Output file",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if self.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ]
        return lines


@dataclass
class DosPlotDraft:
    """Persistent settings for a DOS or PDOS plot form."""

    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    config_outdir: str | None = None
    source_file: str | None = None
    kinds: tuple[str, ...] = ("total",)
    available: tuple[str, ...] = ()
    input_derived: bool = False
    input_summary: str | None = None
    input_note: str | None = None
    output: str | None = None
    force: bool = False
    show: bool = False
    prefix_ambiguous: bool = False

    def argv(self) -> list[str]:
        argv = ["dos", "plot", "--dir", self.directory]
        for kind in self.kinds:
            argv += ["--kind", kind]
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
        default_output = (
            "default names in current directory" if len(self.kinds) > 1 else "dos.png (default)"
        )
        kinds = ", ".join(self.kinds) or "-"
        lines = [
            "DOS plot",
            "Current settings:",
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
            _summary_line(f"  Config    = {self.config or '-'}", keys=("Config file",)),
            _summary_line(
                f"  Prefix override = {self.prefix or '-'}",
                required=self.prefix_ambiguous,
                keys=("Prefix override",),
            ),
            _summary_line(
                f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                keys=("Outdir override",) if self.outdir is not None else (),
            ),
            *_input_state_lines(
                self.input_summary,
                self.input_note,
                keys=("Config file",),
            ),
            _summary_line(f"  File      = {self.source_file or '-'}", keys=("DOS/PDOS file",)),
            _summary_line(
                f"  Kinds     = {kinds}",
                required=not self.kinds,
                keys=("Result kinds",),
            ),
            _summary_line(
                f"  Output    = {self.output or default_output}",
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
        return lines


_PAO_PLOT_KIND_SELECTORS = {
    "eps": ("component", "part", "yscale", "linthresh"),
    "sigma": ("component", "part", "yscale", "linthresh"),
    "cond": ("component", "spin"),
    "linresp": ("label",),
    "sigma-dc": ("column", "temperature", "mu"),
    "hall": ("column", "temperature", "mu"),
    "nernst": ("column", "temperature", "mu"),
    "mobility": ("column", "temperature", "mu"),
}
_PAO_PLOT_SELECTOR_ORDER = (
    "component",
    "part",
    "yscale",
    "linthresh",
    "column",
    "temperature",
    "mu",
    "spin",
    "label",
)


def _pao_plot_selector_fields(
    kinds: Sequence[str],
    *,
    file_mode: bool,
) -> tuple[str, ...]:
    if file_mode:
        return _PAO_PLOT_SELECTOR_ORDER
    active: set[str] = set()
    for kind in kinds:
        active.update(_PAO_PLOT_KIND_SELECTORS.get(kind, ()))
    return tuple(field for field in _PAO_PLOT_SELECTOR_ORDER if field in active)


@dataclass
class OtherResultsDraft:
    """Persistent settings for one optics/PAO/EPC result form."""

    family: str
    action: str
    directory: str = "."
    config: str | None = None
    prefix: str | None = None
    outdir: str | None = None
    config_outdir: str | None = None
    source_file: str | None = None
    kinds: tuple[str, ...] = ()
    available: tuple[str, ...] = ()
    input_derived: bool = False
    input_summary: str | None = None
    input_note: str | None = None
    output_format: str = "csv"
    component: str = "all"
    part: str = "both"
    yscale: str = "linear"
    linthresh: str | None = None
    column: str | None = None
    temperature: str | None = None
    mu: str | None = None
    spin: str | None = None
    label: str | None = None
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
        elif self.family == "epc" and self.config:
            argv += ["--config", self.config]
        if self.source_file:
            argv += ["--file", self.source_file]
        if self.family in {"pao", "epc"}:
            for kind in self.kinds:
                argv += ["--kind", kind]
        if self.action == "extract":
            argv += ["--format", self.output_format]
        elif self.family in {"optics", "pao"}:
            argv += ["--component", self.component, "--part", self.part]
            if self.family == "pao":
                if self.yscale != "linear":
                    argv += ["--yscale", self.yscale]
                    if self.yscale == "symlog" and self.linthresh:
                        argv += ["--linthresh", self.linthresh]
                if self.column:
                    argv += ["--column", self.column]
                if self.temperature:
                    argv += ["--temperature", self.temperature]
                if self.mu:
                    argv += ["--mu", self.mu]
                if self.spin:
                    argv += ["--spin", self.spin]
                if self.label:
                    argv += ["--label", self.label]
        if self.output:
            argv += ["-o", self.output]
        if self.force:
            argv.append("--force")
        if self.action == "plot" and self.show:
            argv.append("--show")
        return argv

    def plot_selector_fields(self) -> tuple[str, ...]:
        """Return the plot selectors that apply to the selected result kinds."""

        if self.action != "plot":
            return ()
        if self.family == "optics":
            return ("component", "part")
        if self.family != "pao":
            return ()
        return _pao_plot_selector_fields(
            self.kinds,
            file_mode=self.source_file is not None,
        )

    def header_lines(self) -> list[str]:
        effective_family = _OTHER_FAMILY_LABELS[self.family]
        lines = [
            f"{effective_family} {self.action}",
            "Current settings:",
            _summary_line(f"  Run dir   = {self.directory}", keys=("Run directory",)),
        ]
        if self.family in {"optics", "pao"}:
            lines.extend(
                [
                    _summary_line(
                        f"  Config    = {self.config or '-'}",
                        keys=("Config file (optional; default ares.toml)",),
                    ),
                    _summary_line(
                        f"  Prefix override = {self.prefix or '-'}",
                        required=self.prefix_ambiguous,
                        keys=("Prefix override (optional)",),
                    ),
                    _summary_line(
                        f"  Outdir    = {self.outdir or self.config_outdir or '-'}",
                        keys=("Outdir override (optional)",) if self.outdir is not None else (),
                    ),
                ]
            )
            config_keys = ("Config file (optional; default ares.toml)",)
        elif self.family == "epc":
            lines.append(
                _summary_line(
                    f"  Input     = {self.config or '-'}",
                    keys=("EPC input file (optional)",),
                )
            )
            config_keys = ("EPC input file (optional)",)
        else:
            config_keys = ()
        if config_keys:
            lines.extend(
                _input_state_lines(
                    self.input_summary,
                    self.input_note,
                    keys=config_keys,
                )
            )
        lines.append(
            _summary_line(
                f"  File      = {self.source_file or '-'}",
                keys=("Result file (optional; blank uses directory lookup)",),
            )
        )
        if self.family in {"pao", "epc"}:
            kinds = ", ".join(self.kinds) or ("from file" if self.source_file else "-")
            lines.append(
                _summary_line(
                    f"  Kinds     = {kinds}",
                    required=not self.kinds and not self.source_file,
                    keys=("Result kinds",),
                )
            )
        if self.action == "extract":
            lines.append(
                _summary_line(
                    f"  Format    = {self.output_format}",
                    keys=("Format (csv/tsv/dat/json)",),
                )
            )
            default_output = (
                "default files in current directory" if len(self.kinds) > 1 else "stdout"
            )
        else:
            selectors = set(self.plot_selector_fields())
            if "component" in selectors:
                lines.append(
                    _summary_line(
                        f"  Component = {self.component}",
                        keys=("Component (all/xx/yy/zz/xy/xz/yz)",),
                    )
                )
            if "part" in selectors:
                lines.append(
                    _summary_line(
                        f"  Part      = {self.part}",
                        keys=("Part (real/imag/both)",),
                    )
                )
            if "yscale" in selectors:
                lines.append(
                    _summary_line(
                        f"  Y scale   = {self.yscale}",
                        keys=("Y scale (linear/log/symlog)",),
                    )
                )
            if "linthresh" in selectors and self.yscale == "symlog":
                lines.append(
                    _summary_line(
                        f"  Linthresh = {self.linthresh or '-'}",
                        keys=("Symlog linthresh (optional)",),
                    )
                )
            if "column" in selectors:
                lines.append(
                    _summary_line(
                        f"  Column    = {self.column or '-'}",
                        keys=("Column (optional)",),
                    )
                )
            if "temperature" in selectors:
                lines.append(
                    _summary_line(
                        f"  Temperature = {self.temperature or '-'}",
                        keys=("Temperature in K (optional)",),
                    )
                )
            if "mu" in selectors:
                lines.append(
                    _summary_line(
                        f"  Mu        = {self.mu or '-'}",
                        keys=("Mu in table unit (optional)",),
                    )
                )
            if "spin" in selectors:
                lines.append(
                    _summary_line(
                        f"  Spin      = {self.spin or '-'}",
                        keys=("Spin index (0/1; optional)",),
                    )
                )
            if "label" in selectors:
                lines.append(
                    _summary_line(
                        f"  Label     = {self.label or '-'}",
                        keys=("Linear-response label (optional)",),
                    )
                )
            if self.family == "optics":
                default_output = "optics.png"
            elif len(self.kinds) > 1:
                default_output = "default names in current directory"
            else:
                kind = self.kinds[0] if self.kinds else "result"
                default_output = f"{self.family}_{kind.replace('-', '_')}.png"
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
    source_summary: str | None = None
    source_error: str | None = None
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
                _input_state_lines(
                    self.source_summary,
                    self.source_error,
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
