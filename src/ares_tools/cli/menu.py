"""Interactive numbered menu; the menu only builds CLI argv and calls main()."""

from __future__ import annotations

import math
import shlex
import sys
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path

from ares_tools.ares.config import (
    DERIVE_TASKS,
    INIT_CELL_DOFREE,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
    OPTICS_BROADENING_DEFAULT,
    OPTICS_NPOINTS_DEFAULT,
    OPTICS_OMEGA_MAX_DEFAULT,
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
)
from ares_tools.ares.kpoints import KPOINT_MODES, parse_generators, parse_manual_path
from ares_tools.ares.structure_edit import parse_atom_selection, parse_axes
from ares_tools.ares.structures import read_structure
from ares_tools.core.errors import EXIT_OK, AresToolsError, InputError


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
    cell_dofree: str = "all"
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
        argv += ["-o", self.output]
        if self.force:
            argv.append("--force")
        return argv


@dataclass
class StructureDraft:
    """Currently selected structure file for the structure-editing menu."""

    source: str | None = None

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
    config_init: ConfigInitDraft = field(default_factory=ConfigInitDraft)
    structure: StructureDraft = field(default_factory=StructureDraft)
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
    """Small fixed menu/prompt region; it never enters a full-screen TUI mode."""

    def __init__(self) -> None:
        self._lines = 0
        self._form_lines = 0
        self._header: Callable[[], Sequence[str]] | None = None
        self._ansi = bool(sys.stdin.isatty() and sys.stdout.isatty())

    def set_header(self, header: Callable[[], Sequence[str]]) -> None:
        self._header = header

    def clear_header(self) -> None:
        self._header = None

    def has_header(self) -> bool:
        return self._header is not None

    def _header_lines(self) -> list[str]:
        if self._header is None:
            return []
        return [*self._header(), ""]

    def clear_form(self) -> None:
        if self._form_lines and self._ansi:
            sys.stdout.write(f"\033[{self._form_lines}A\r\033[J")
            sys.stdout.flush()
        self._form_lines = 0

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
        self._form_lines = len(lines) + 1
        return value

    def error(self, message: str) -> None:
        print(message, file=sys.stderr)
        self._form_lines += 1

    def draw(self, lines: Sequence[str], prompt: str = "Select: ") -> None:
        self.clear()
        full_lines = [*self._header_lines(), *lines]
        for line in full_lines:
            print(line)
        print(prompt)
        self._lines = len(full_lines) + 2

    def read(self) -> str:
        return _read("> ")


_ACTIVE_SCREEN: ContextVar[_Screen | None] = ContextVar("_ACTIVE_SCREEN", default=None)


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
        print(message, file=sys.stderr)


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


def _ask_pao_args() -> list[str]:
    args: list[str] = []
    basis = _ask_choice("PAO basis", PAO_BASIS_OPTIONS, default="auto")
    threshold = _ask_text(
        "PAO threshold",
        default="0.95",
        validator=_unit_interval("PAO threshold"),
    )
    shift = _ask_choice("PAO shift", PAO_SHIFT_OPTIONS, default="overlap")
    nspinor = _ask_choice("PAO nspinor", ("1", "2"), default="1")
    interp = _ask_yes_no("Enable PAO interpolation?", default=True)
    acbn0 = _ask_yes_no("Enable ACBN0 U iteration?", default=False)
    args += [
        "--pao-basis",
        basis,
        "--pao-threshold",
        threshold,
        "--pao-shift",
        shift,
        "--pao-nspinor",
        nspinor,
    ]
    if interp:
        args.append("--pao-interp")
    if not acbn0:
        return args
    args.append("--pao-acbn0")
    max_iter = _ask_text(
        "ACBN0 max iterations",
        default="1",
        validator=_int_in_range("ACBN0 max iterations", 1, 100),
    )
    restart = _ask_choice(
        "PAO ACBN0 restart",
        PAO_ACBN0_RESTART_OPTIONS,
        default="off",
    )
    restart_dir = ""
    if restart != "off":
        restart_dir = _ask_text("ACBN0 restart directory")
        if restart == "load":
            max_iter = "1"
    args += ["--pao-acbn0-max-iter", max_iter]
    if restart != "off":
        args += ["--pao-acbn0-restart", restart, "--pao-acbn0-restart-dir", restart_dir]
    eacbn0 = _ask_yes_no("Enable eACBN0 U/V iteration?", default=False)
    if eacbn0:
        args.append("--pao-eacbn0")
        eacbn0_max_iter = _ask_text(
            "eACBN0 max iterations",
            default="50",
            validator=_int_in_range("eACBN0 max iterations", 1, 100),
        )
        if restart == "load":
            eacbn0_max_iter = "1"
        args += ["--pao-eacbn0-max-iter", eacbn0_max_iter]
        v_cutoff = _ask_text(
            "eACBN0 V cutoff (Angstrom)",
            default="2.6",
            validator=_positive_float("eACBN0 V cutoff"),
        )
        args += ["--pao-eacbn0-v-cutoff", v_cutoff]
        pairs = _ask_optional("eACBN0 pairs file")
        if pairs:
            args += ["--pao-eacbn0-pairs", pairs]
    if _ask_yes_no("Write Hubbard card?", default=False):
        args.append("--pao-hubbard-card")
    return args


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
                return ""
            else:
                _prompt_error("Input is required.")
                continue
        if validator is None:
            return value
        try:
            return validator(value)
        except ValueError as error:
            _prompt_error(str(error))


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
    preamble = f"{prompt}{required}{suffix}:\n  {options}"
    while True:
        value = _prompt_read(preamble)
        if not value:
            if default is not None:
                return default
            if allow_empty:
                return ""
            _prompt_error(f"Choose a number or one of: {', '.join(choices)}")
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
            _prompt_error(f"Ambiguous choice {value!r}: {', '.join(prefix)}")
        else:
            _prompt_error(f"Invalid choice. Use a number or one of: {', '.join(choices)}")


def _ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = " [Y/n]" if default else " [y/N]"
    while True:
        value = _prompt_read(f"{prompt}{suffix}:").lower()
        if not value:
            return default
        if value in {"y", "yes"}:
            return True
        if value in {"n", "no"}:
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


def _execute(ctx: MenuContext, argv: Sequence[str], *, confirm: bool = False) -> int | None:
    ctx.screen.clear_form()
    print(f"arestools {shlex.join(argv)}")
    if confirm and not _ask_yes_no("Run this command?", default=True):
        ctx.screen.clear_form()
        return None
    if confirm:
        ctx.screen.clear_form()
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


def _ask_structure_output(source: str) -> str:
    def validate(value: str) -> str:
        if Path(value).resolve() == Path(source).resolve():
            raise ValueError("output structure must differ from the input structure")
        return value

    return _ask_text("Output structure", default="edited.cell", validator=validate)


def _ask_structure_force() -> bool:
    return _ask_yes_no("Overwrite existing output?", default=False)


def _structure_header_lines(draft: StructureDraft) -> list[str]:
    return [
        "Structure editing",
        "Current settings:",
        f"  Structure = {draft.summary()}",
    ]


def _structure_menu_lines() -> list[str]:
    return [
        "1. Structure file",
        "2. Supercell",
        "3. Fix atoms",
        "4. Vacuum layer",
        "5. Center along z",
        "0. Back",
        "q. Quit",
    ]


def _edit_structure_file(ctx: MenuContext) -> None:
    draft = ctx.structure
    draft.source = _ask_text(
        "Structure file",
        default=draft.current_source(),
        validator=_validate_file,
    )


def _action_structure(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.structure
    screen.set_header(lambda: _structure_header_lines(draft))
    try:
        while True:
            screen.draw(_structure_menu_lines(), "Select: ")
            choice = screen.read()
            screen.clear()
            if choice in {"q", "quit"}:
                raise _MenuQuit
            if choice in {"0", "b"}:
                return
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
                print(f"Invalid selection: {choice!r}", file=sys.stderr)
    finally:
        screen.clear_header()
        screen.clear()


def _action_structure_supercell(ctx: MenuContext) -> None:
    source = ctx.structure.current_source()
    repeat = _ask_text(
        "Supercell repeats (NX NY NZ)",
        default="1 1 1",
        validator=_int_triplet("Supercell repeats", minimum=1),
    )
    output = _ask_structure_output(source)
    argv = ["structure", "supercell", source, "-o", output, "--repeat", *repeat.split()]
    if _ask_structure_force():
        argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_structure_fix(ctx: MenuContext) -> None:
    source = ctx.structure.current_source()
    try:
        structure = read_structure(source)
    except AresToolsError as error:
        print(error, file=sys.stderr)
        return
    atoms = _ask_text(
        "Atoms (1-based indices/ranges)",
        validator=_atom_selector_validator(structure.natoms),
    )
    axes = _ask_text("Axes (x/y/z combination)", default="xyz", validator=_validate_axes)
    output = _ask_structure_output(source)
    argv = ["structure", "fix", source, "-o", output, "--atoms", atoms, "--axes", axes]
    if _ask_structure_force():
        argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_structure_vacuum(ctx: MenuContext) -> None:
    source = ctx.structure.current_source()
    thickness = _ask_text(
        "Vacuum thickness per side (Angstrom)",
        default="15.0",
        validator=_positive_float("Thickness"),
    )
    axis = _ask_choice("Vacuum axis", ("a", "b", "c"), default="c")
    output = _ask_structure_output(source)
    argv = [
        "structure",
        "vacuum",
        source,
        "-o",
        output,
        "--thickness",
        thickness,
        "--axis",
        axis,
    ]
    if _ask_structure_force():
        argv.append("--force")
    _execute_and_exit(ctx, argv)


def _action_structure_align_z(ctx: MenuContext) -> None:
    source = ctx.structure.current_source()
    output = _ask_structure_output(source)
    argv = ["structure", "align-z", source, "-o", output]
    if _ask_structure_force():
        argv.append("--force")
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
    pao_argv: list[str] = []
    if task == "pao":
        pao_argv = _ask_pao_args()
    elif task == "nscf" and _ask_yes_no("Attach PAO projection block?", default=False):
        pao_argv = ["--attach-pao", *_ask_pao_args()]
    optics_argv: list[str] = []
    if task == "optics":
        optics_mode = _ask_choice(
            "Optics input",
            ("direct", "fragment"),
            default="direct",
        )
        if optics_mode == "fragment":
            optics_file = _ask_text("Optics fragment file", validator=_validate_file)
            optics_argv = ["--optics-file", optics_file]
        else:
            omega_max = _ask_text(
                "Optics omega_max (Ha)",
                default=str(OPTICS_OMEGA_MAX_DEFAULT),
                validator=_positive_float("omega_max"),
            )
            npoints = _ask_text(
                "Optics npoints",
                default=str(OPTICS_NPOINTS_DEFAULT),
                validator=_int_at_least("npoints", 2),
            )
            broadening = _ask_text(
                "Optics broadening (Ha)",
                default=str(OPTICS_BROADENING_DEFAULT),
                validator=_positive_float("broadening"),
            )
            optics_argv = [
                "--optics-omega-max",
                omega_max,
                "--optics-npoints",
                npoints,
                "--optics-broadening",
                broadening,
            ]
    cell_dofree = None
    if task == "vc-relax":
        cell_dofree = _ask_choice(
            "Cell degrees of freedom",
            INIT_CELL_DOFREE,
            default="all",
        )
    if output:
        argv += ["-o", output]
        if _ask_yes_no("Overwrite existing output if needed?", default=False):
            argv.append("--force")
    if cell_dofree is not None:
        argv += ["--cell-dofree", cell_dofree]
    argv += optics_argv
    argv += pao_argv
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
    draft.structure = _ask_clearable("Structure file", draft.structure, _validate_file)
    draft.outdir = _ask_clearable("Outdir", draft.outdir)


def _edit_config_kpoints(ctx: MenuContext) -> None:
    draft = ctx.config_init.kpoints
    mode = _ask_choice("K-point mode", KPOINT_MODES)
    draft.reset(mode)
    if mode == "automatic":
        draft.grid = _ask_text(
            "Grid (NX NY NZ)",
            default="4 4 4",
            validator=_int_triplet("Grid", minimum=1),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ)",
            allow_empty=True,
            validator=_int_triplet("Shift", minimum=0, maximum=1),
        )
    elif mode == "spacing":
        draft.spacing = _ask_text(
            "Spacing",
            default="0.2",
            validator=_positive_float("Spacing"),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ)",
            allow_empty=True,
            validator=_float_triplet("Shift"),
        )
    elif mode == "reduced":
        draft.generators = _ask_text(
            "Generators (three rows, semicolon-separated)",
            validator=_validate_generators,
        )
        draft.shift = _ask_optional("Shift (SX SY SZ)")
    elif mode == "explicit":
        draft.points = _ask_text("Points file", validator=_validate_file)
    elif mode == "line":
        draft.npoints = _ask_text(
            "Points per segment",
            default="20",
            validator=_positive_int("npoints"),
        )
        source = _ask_choice("Path source", ("text", "file", "auto"), default="text")
        if source == "text":
            draft.path = _ask_text("Path text", validator=_validate_manual_path)
        elif source == "file":
            draft.path_file = _ask_text("Path file", validator=_validate_file)
        else:
            draft.auto_path = True
            draft.pbc = _ask_text(
                "PBC (PX PY PZ)",
                allow_empty=True,
                validator=_int_triplet("PBC", minimum=0, maximum=1),
            )


def _edit_config_advanced_spin(ctx: MenuContext) -> None:
    draft = ctx.config_init
    nspin = _ask_clearable("NSPIN (1/2/4)", draft.nspin, _validate_nspin)
    draft.nspin = nspin
    draft.lspinorb = _ask_yes_no("Enable LSPINORB?", default=draft.lspinorb)
    draft.starting_magnetization = _ask_list(
        "Starting magnetization entries",
        draft.starting_magnetization,
        _validate_magnetization_entry,
    )
    draft.spin_angle = _ask_list("Spin angle entries", draft.spin_angle, _validate_spin_angle_entry)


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
    draft.hubbard = _ask_list("Hubbard entries", draft.hubbard, _validate_hubbard_entry)
    draft.hubbard_atom = _ask_list(
        "Hubbard atom entries", draft.hubbard_atom, _validate_atom_hubbard_entry
    )
    draft.dftu_formulation = (
        _ask_choice(
            "DFT+U formulation",
            INIT_CELL_DOFREE,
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
    draft.v_pairs = _ask_clearable("V-pairs file", draft.v_pairs, _validate_file)


def _edit_config_advanced_cutoff(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.ecut = _ask_clearable("ECUT (Ha)", draft.ecut, _nonnegative_float("ECUT"))
    draft.erho = _ask_clearable("ERHO (Ha)", draft.erho, _nonnegative_float("ERHO"))
    draft.fft_grid = _ask_clearable(
        "FFT grid (N1 N2 N3)", draft.fft_grid, _int_triplet("FFT grid", minimum=1)
    )


def _edit_config_advanced_species(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.species = _ask_list(
        "Species entries (LABEL:PSEUDO)", draft.species, _validate_species_entry
    )
    pseudo_dir = _ask_clearable("Pseudo directory", draft.pseudo_dir)
    draft.pseudo_dir = pseudo_dir or "."


def _edit_config_advanced_prefix(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.prefix = _ask_clearable("Prefix", draft.prefix)


def _edit_config_cell_dofree(ctx: MenuContext) -> None:
    draft = ctx.config_init
    if draft.task != "vc-relax":
        print(
            f"Cell constraints are only used by vc-relax; current task is {draft.task!r}.",
            file=sys.stderr,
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
        "Input file generation",
        "Current settings:",
        f"  Task      = {draft.task}",
        f"  Structure = {structure_display}",
        f"  Outdir    = {outdir_display}",
        f"  K-points  = {kpoints_display}",
        f"  Advanced  = {draft.advanced_summary()}",
        f"  Output    = {draft.output}",
        f"  Overwrite = {'yes' if draft.force else 'no'}",
    ]


def _config_init_lines(draft: ConfigInitDraft) -> list[str]:
    return [
        "1. Task",
        "2. Structure / outdir",
        "3. K-points"
        + (f" ({draft.kpoints.mode})" if draft.kpoints.mode is not None else " (required)"),
        "4. Advanced",
        "5. Output path",
        f"6. Overwrite output ({'yes' if draft.force else 'no'})",
        "7. Generate input file and exit",
        "0. Back",
        "q. Quit",
    ]


def _action_config_init(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.config_init
    screen.set_header(lambda: _config_init_header_lines(draft))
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
            elif choice == "6":
                draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)
            elif choice == "7":
                if draft.kpoints.mode is None:
                    print("K-points are not set; choose option 3 first.", file=sys.stderr)
                    continue
                _execute_and_exit(ctx, draft.to_argv(), confirm=True)
            else:
                print(f"Invalid selection: {choice!r}", file=sys.stderr)
    finally:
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
        MenuItem("Cell constraints (vc-relax)", action=_edit_config_cell_dofree),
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
        MenuItem("Structure editing", action=_action_structure),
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
    token = _ACTIVE_SCREEN.set(ctx.screen)
    try:
        _run_node(TOP_MENU, ctx, root=True)
    except _MenuQuit:
        ctx.screen.clear()
        return EXIT_OK
    finally:
        _ACTIVE_SCREEN.reset(token)
    return EXIT_OK
