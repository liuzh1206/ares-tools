"""Interactive numbered menu; the menu only builds CLI argv and calls main()."""

from __future__ import annotations

import shlex
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ares_tools.ares.config import (
    DERIVE_TASKS,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
)
from ares_tools.ares.kpoints import KPOINT_MODES
from ares_tools.core.errors import EXIT_OK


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
            parts.append(f"pbc={self.pbc}")
        return " ".join(parts)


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
    species: list[str] = field(default_factory=list)
    pseudo_dir: str = "."
    prefix: str | None = None
    output: str = "ares.toml"
    force: bool = False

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
        argv += ["-o", self.output]
        if self.force:
            argv.append("--force")
        return argv


@dataclass
class MenuContext:
    """Per-session menu state; it does not persist to disk."""

    execute: Callable[[Sequence[str]], int]
    config_init: ConfigInitDraft = field(default_factory=ConfigInitDraft)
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


class _Screen:
    """Small fixed menu region; it never enters a full-screen TUI mode."""

    def __init__(self) -> None:
        self._lines = 0
        self._ansi = bool(sys.stdin.isatty() and sys.stdout.isatty())

    def clear(self) -> None:
        if self._lines and self._ansi:
            sys.stdout.write(f"\033[{self._lines}A\r\033[J")
            sys.stdout.flush()
        self._lines = 0

    def draw(self, lines: Sequence[str], prompt: str = "Select: ") -> None:
        self.clear()
        for line in lines:
            print(line)
        print(prompt, end="", flush=True)
        self._lines = len(lines) + 1

    def read(self) -> str:
        return _read("")


def _read(prompt: str = "") -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt) as error:
        print()
        raise _MenuQuit from error


def _ask_text(
    prompt: str,
    default: str | None = None,
    *,
    allow_empty: bool = False,
) -> str:
    suffix = f" [{default}]" if default is not None else ""
    required = " (required)" if default is None and not allow_empty else ""
    while True:
        value = _read(f"{prompt}{required}{suffix}: ")
        if value:
            return value
        if default is not None:
            return default
        if allow_empty:
            return ""
        print("Input is required.", file=sys.stderr)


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
    while True:
        value = _read(f"{prompt}{required} ({options}){suffix}: ")
        if not value:
            if default is not None:
                return default
            if allow_empty:
                return ""
            print(f"Choose a number or one of: {', '.join(choices)}", file=sys.stderr)
            continue
        if value.isdigit():
            index = int(value)
            if 1 <= index <= len(choices):
                return choices[index - 1]
        lowered = value.lower()
        exact = [choice for choice in choices if choice.lower() == lowered]
        if len(exact) == 1:
            return exact[0]
        prefix = [choice for choice in choices if choice.lower().startswith(lowered)]
        if len(prefix) == 1:
            return prefix[0]
        if len(prefix) > 1:
            print(f"Ambiguous choice {value!r}: {', '.join(prefix)}", file=sys.stderr)
        else:
            print(f"Invalid choice. Use a number or one of: {', '.join(choices)}", file=sys.stderr)


def _ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = " [Y/n]" if default else " [y/N]"
    while True:
        value = _read(f"{prompt}{suffix}: ").lower()
        if not value:
            return default
        if value in {"y", "yes"}:
            return True
        if value in {"n", "no"}:
            return False
        print("Answer y or n.", file=sys.stderr)


def _ask_list(prompt: str, current: Sequence[str]) -> list[str]:
    default = ",".join(current) if current else None
    value = _ask_text(
        f"{prompt} (comma-separated; '-' clears)",
        default=default,
        allow_empty=True,
    )
    if value == "-":
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def _ask_clearable(prompt: str, current: str | None) -> str | None:
    value = _ask_text(
        f"{prompt} ('-' clears; blank keeps)",
        default=current,
        allow_empty=True,
    )
    if value == "-":
        return None
    return value or None


def _execute(ctx: MenuContext, argv: Sequence[str], *, confirm: bool = False) -> int | None:
    print(f"arestools {shlex.join(argv)}")
    if confirm and not _ask_yes_no("Run this command?", default=True):
        return None
    code = int(ctx.execute(argv))
    if code != 0:
        print(f"Command exited with code {code}.", file=sys.stderr)
    return code


def _execute_and_exit(ctx: MenuContext, argv: Sequence[str], *, confirm: bool = False) -> None:
    code = _execute(ctx, argv, confirm=confirm)
    if code == 0:
        raise _MenuQuit


def _node_lines(node: MenuNode, root: bool) -> list[str]:
    lines = [node.title]
    for index, item in enumerate(node.items, start=1):
        lines.append(f"  {index}. {item.label}")
    lines.append("  0. Exit" if root else "  0. Back")
    lines.append("  q. Quit")
    return lines


def _run_node(node: MenuNode, ctx: MenuContext, *, root: bool = False) -> None:
    while True:
        ctx.screen.draw(_node_lines(node, root), "Select: ")
        choice = ctx.screen.read()
        ctx.screen.clear()
        if choice in {"q", "quit"}:
            raise _MenuQuit
        if choice in {"0", "b"}:
            if root:
                raise _MenuQuit
            return
        if not choice.isdigit():
            print(f"Invalid selection: {choice!r}", file=sys.stderr)
            continue
        index = int(choice)
        if not 1 <= index <= len(node.items):
            print(f"Invalid selection: {choice!r}", file=sys.stderr)
            continue
        item = node.items[index - 1]
        if item.node is not None:
            _run_node(item.node, ctx)
        elif item.action is not None:
            item.action(ctx)


def _action_help(ctx: MenuContext) -> None:
    _execute(ctx, ["--help"])


def _action_version(ctx: MenuContext) -> None:
    _execute(ctx, ["--version"])


def _action_inspect(ctx: MenuContext) -> None:
    directory = _ask_text("Run directory", default=".")
    config = _ask_optional("Config file")
    prefix = _ask_optional("Prefix override")
    outdir = _ask_optional("Outdir override")
    as_json = _ask_yes_no("JSON output?", default=False)
    argv = ["inspect", "--dir", directory]
    if config:
        argv += ["--config", config]
    if prefix:
        argv += ["--prefix", prefix]
    if outdir:
        argv += ["--outdir", outdir]
    if as_json:
        argv.append("--json")
    _execute_and_exit(ctx, argv)


def _action_bands_extract(ctx: MenuContext) -> None:
    directory = _ask_text("Run directory", default=".")
    source_file = _ask_optional("Eigen/bands file")
    spin = _ask_choice("Spin", ("all", "up", "down"), default="all")
    output_format = _ask_choice("Format", ("csv", "tsv", "json"), default="csv")
    output = _ask_optional("Output file (blank for stdout)")
    argv = ["bands", "extract", "--dir", directory]
    if source_file:
        argv += ["--file", source_file]
    argv += ["--spin", spin, "--format", output_format]
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_bands_plot(ctx: MenuContext) -> None:
    directory = _ask_text("Run directory", default=".")
    source_file = _ask_optional("Eigen/bands file")
    output = _ask_optional("Output image")
    show = _ask_yes_no("Show figure?", default=False)
    argv = ["bands", "plot", "--dir", directory]
    if source_file:
        argv += ["--file", source_file]
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    if show:
        argv.append("--show")
    _execute_and_exit(ctx, argv)


def _action_dos_extract(ctx: MenuContext, kind: str) -> None:
    directory = _ask_text("Run directory", default=".")
    source_file = _ask_optional("DOS/PDOS file")
    spin = _ask_choice("Spin", ("all", "up", "down"), default="all")
    output_format = _ask_choice("Format", ("csv", "tsv", "json"), default="csv")
    output = _ask_optional("Output file (blank for stdout)")
    argv = ["dos", "extract", "--dir", directory, "--kind", kind]
    if source_file:
        argv += ["--file", source_file]
    argv += ["--spin", spin, "--format", output_format]
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_dos_plot(ctx: MenuContext, kind: str) -> None:
    directory = _ask_text("Run directory", default=".")
    output = _ask_optional("Output image")
    show = _ask_yes_no("Show figure?", default=False)
    argv = ["dos", "plot", "--dir", directory, "--kind", kind]
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    if show:
        argv.append("--show")
    _execute_and_exit(ctx, argv)


def _action_config_derive(ctx: MenuContext) -> None:
    source = _ask_optional("Source SCF config")
    task = _ask_choice("Target task", DERIVE_TASKS)
    structure = _ask_optional("Structure override")
    kpoints = _ask_optional("K-point fragment file")
    output = _ask_optional("Output config")
    argv = ["config", "derive", "--task", task]
    if source:
        argv += ["--from", source]
    if structure:
        argv += ["--structure", structure]
    if kpoints:
        argv += ["--kpoints", kpoints]
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_config_check(ctx: MenuContext) -> None:
    source = _ask_text("Configuration file", default="ares.toml")
    as_json = _ask_yes_no("JSON output?", default=False)
    argv = ["config", "check", source]
    if as_json:
        argv.append("--json")
    _execute_and_exit(ctx, argv)


def _action_config_apply(ctx: MenuContext) -> None:
    target = _ask_text("Target config", default="ares.toml")
    fragment = _ask_text("Fragment file")
    replace = _ask_yes_no("Replace existing section?", default=False)
    dry_run = _ask_yes_no("Dry run only?", default=False)
    argv = ["config", "apply", "--target", target, "--fragment", fragment]
    if replace:
        argv.append("--replace")
    if dry_run:
        argv.append("--dry-run")
    _execute_and_exit(ctx, argv)


def _edit_config_task(ctx: MenuContext) -> None:
    ctx.config_init.task = _ask_choice("Task", INIT_TASKS, default=ctx.config_init.task)


def _edit_config_structure(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.structure = _ask_clearable("Structure file", draft.structure)
    draft.outdir = _ask_clearable("Outdir", draft.outdir)


def _edit_config_kpoints(ctx: MenuContext) -> None:
    draft = ctx.config_init.kpoints
    mode = _ask_choice("K-point mode", KPOINT_MODES)
    draft.reset(mode)
    if mode == "automatic":
        draft.grid = _ask_text("Grid (NX NY NZ)", default="4 4 4")
        draft.shift = _ask_optional("Shift (SX SY SZ)")
    elif mode == "spacing":
        draft.spacing = _ask_text("Spacing", default="0.2")
        draft.shift = _ask_optional("Shift (SX SY SZ)")
    elif mode == "reduced":
        draft.generators = _ask_text("Generators (three rows, semicolon-separated)")
        draft.shift = _ask_optional("Shift (SX SY SZ)")
    elif mode == "explicit":
        draft.points = _ask_text("Points file")
    elif mode == "line":
        draft.npoints = _ask_text("Points per segment", default="20")
        source = _ask_choice("Path source", ("text", "file", "auto"), default="text")
        if source == "text":
            draft.path = _ask_text("Path text")
        elif source == "file":
            draft.path_file = _ask_text("Path file")
        else:
            draft.auto_path = True
            draft.pbc = _ask_optional("PBC (PX PY PZ)")


def _edit_config_advanced_spin(ctx: MenuContext) -> None:
    draft = ctx.config_init
    nspin = _ask_clearable("NSPIN (1/2/4)", draft.nspin)
    draft.nspin = nspin
    draft.lspinorb = _ask_yes_no("Enable LSPINORB?", default=draft.lspinorb)
    draft.starting_magnetization = _ask_list(
        "Starting magnetization entries", draft.starting_magnetization
    )
    draft.spin_angle = _ask_list("Spin angle entries", draft.spin_angle)


def _edit_config_advanced_xc(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.input_dft = _ask_clearable("INPUT_DFT", draft.input_dft)
    draft.xc_backend = (
        _ask_choice(
            "XC backend",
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
        "vdW correction",
        INIT_VDW_RECIPES,
        default=current,
    )
    if draft.vdw_correction == "none":
        draft.vdw_correction = None


def _edit_config_advanced_dftu(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.hubbard = _ask_list("Hubbard entries", draft.hubbard)
    draft.hubbard_atom = _ask_list("Hubbard atom entries", draft.hubbard_atom)
    draft.dftu_formulation = (
        _ask_choice(
            "DFT+U formulation",
            INIT_DFTU_FORMULATIONS,
            default=draft.dftu_formulation,
            allow_empty=True,
        )
        or None
    )
    draft.dftu_projector = (
        _ask_choice(
            "DFT+U projector",
            INIT_DFTU_PROJECTORS,
            default=draft.dftu_projector,
            allow_empty=True,
        )
        or None
    )
    draft.v_pairs = _ask_clearable("V-pairs file", draft.v_pairs)


def _edit_config_advanced_cutoff(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.ecut = _ask_clearable("ECUT (Ha)", draft.ecut)
    draft.erho = _ask_clearable("ERHO (Ha)", draft.erho)
    draft.fft_grid = _ask_clearable("FFT grid (N1 N2 N3)", draft.fft_grid)


def _edit_config_advanced_species(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.species = _ask_list("Species entries (LABEL:PSEUDO)", draft.species)
    pseudo_dir = _ask_clearable("Pseudo directory", draft.pseudo_dir)
    draft.pseudo_dir = pseudo_dir or "."


def _edit_config_advanced_prefix(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.prefix = _ask_clearable("Prefix", draft.prefix)


def _config_init_lines(draft: ConfigInitDraft) -> list[str]:
    structure_display = draft.structure or (
        "final cell in outdir (default)" if draft.outdir else "ares.cell (default)"
    )
    outdir_display = draft.outdir or "out (default)"
    kpoints_display = draft.kpoints.summary()
    if draft.kpoints.mode is None:
        kpoints_display = "not set (required)"
    return [
        "Input file generation",
        "Current settings:",
        f"  Task      = {draft.task}",
        f"  Structure = {structure_display}",
        f"  Outdir    = {outdir_display}",
        f"  K-points  = {kpoints_display}",
        f"  Advanced  = {draft.advanced_summary()}",
        f"  Output    = {draft.output}",
        "",
        "1. Task",
        "2. Structure / outdir",
        "3. K-points"
        + (f" ({draft.kpoints.mode})" if draft.kpoints.mode is not None else " (required)"),
        "4. Advanced",
        "5. Output",
        "6. Generate input file and exit",
        "0. Back",
        "q. Quit",
    ]


def _action_config_init(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.config_init
    try:
        while True:
            screen.draw(_config_init_lines(draft), "Select: ")
            choice = screen.read()
            screen.clear()
            if choice in {"q", "quit"}:
                raise _MenuQuit
            if choice in {"0", "b"}:
                return
            if choice == "1":
                _edit_config_task(ctx)
            elif choice == "2":
                _edit_config_structure(ctx)
            elif choice == "3":
                _edit_config_kpoints(ctx)
            elif choice == "4":
                _run_node(_ADVANCED_INIT_MENU, ctx)
            elif choice == "5":
                draft.output = _ask_text("Output config", default=draft.output)
                draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)
            elif choice == "6":
                if draft.kpoints.mode is None:
                    print("K-points are not set; choose option 3 first.", file=sys.stderr)
                    continue
                _execute_and_exit(ctx, draft.to_argv(), confirm=True)
            else:
                print(f"Invalid selection: {choice!r}", file=sys.stderr)
    finally:
        screen.clear()


def _action_dos_extract_total(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "total")


def _action_dos_extract_pdos(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "pdos")


def _action_dos_plot_total(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "total")


def _action_dos_plot_pdos(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "pdos")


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
    "Input file generation > Advanced",
    (
        MenuItem("Spin/SOC", action=_edit_config_advanced_spin),
        MenuItem("XC/hybrid", action=_edit_config_advanced_xc),
        MenuItem("vdW", action=_edit_config_advanced_vdw),
        MenuItem("DFT+U/V", action=_edit_config_advanced_dftu),
        MenuItem("Cutoff/FFT", action=_edit_config_advanced_cutoff),
        MenuItem("Species / pseudo directory", action=_edit_config_advanced_species),
        MenuItem("Prefix", action=_edit_config_advanced_prefix),
    ),
)

CONFIGURATION_MENU = MenuNode(
    "Derive / check / apply configuration",
    (
        MenuItem("Derive target configuration", action=_action_config_derive),
        MenuItem("Check configuration", action=_action_config_check),
        MenuItem("Apply section fragment", action=_action_config_apply),
    ),
)

TOP_MENU = MenuNode(
    "arestools menu",
    (
        MenuItem("Input file generation", action=_action_config_init),
        MenuItem("Run inspection", action=_action_inspect),
        MenuItem("Bands extraction / plotting", node=BANDS_MENU),
        MenuItem("DOS/PDOS extraction / plotting", node=DOS_MENU),
        MenuItem("Derive / check / apply configuration", node=CONFIGURATION_MENU),
        MenuItem("Help", action=_action_help),
        MenuItem("Version", action=_action_version),
    ),
)


def run(execute: Callable[[Sequence[str]], int]) -> int:
    """Run the menu until exit; every action calls the same CLI entry point."""
    ctx = MenuContext(execute=execute)
    try:
        _run_node(TOP_MENU, ctx, root=True)
    except _MenuQuit:
        ctx.screen.clear()
        return EXIT_OK
    return EXIT_OK
