"""Generic interactive menu engine and compatibility exports."""

from __future__ import annotations

import copy
import io
import os
import re
import shlex
import shutil
import sys
import unicodedata
from collections.abc import Callable, Sequence
from contextlib import redirect_stderr
from contextvars import ContextVar
from dataclasses import dataclass, field, fields

from .formatting import (
    _ACTIVE_TOUCHED,
    _COLOR_COMMAND,
    _COLOR_ERROR,
    _COLOR_NOTE,
    _COLOR_SUCCESS,
    _COLOR_WARNING,
    _color_line,
)
from .state import (
    BandsExtractDraft,
    BandsPlotDraft,
    ConfigApplyDraft,
    ConfigCheckDraft,
    ConfigInitDraft,
    DosExtractDraft,
    DosPlotDraft,
    EpcInputDraft,
    InspectDraft,
    NscfDraft,
    OtherResultsDraft,
    PaoDraft,
    PaoModelDraft,
    PaoPropertyDraft,
    StructureDraft,
)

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
    """Return the terminal width, preferring the real tty over stale COLUMNS."""

    columns = 0
    fileno = getattr(sys.stdout, "fileno", None)
    if callable(fileno):
        try:
            columns = os.get_terminal_size(fileno()).columns
        except (OSError, ValueError):
            columns = 0
    if columns <= 0:
        columns = shutil.get_terminal_size(fallback=(80, 24)).columns
    return max(1, columns)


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


def _print_error(message: str) -> None:
    lines = message.splitlines() or [""]
    for line in lines:
        print(_color_line(f"!!! ERROR {line}", _COLOR_ERROR, sys.stderr), file=sys.stderr)


class _MenuQuit(Exception):
    """Leave the menu completely."""


class _MenuBack(Exception):
    """Leave the current prompt/menu level without exiting the menu."""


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
    dos_extract: DosExtractDraft = field(default_factory=DosExtractDraft)
    dos_plot: DosPlotDraft = field(default_factory=DosPlotDraft)
    other_optics_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("optics", "extract", kinds=("optics",))
    )
    other_optics_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("optics", "plot", kinds=("optics",))
    )
    other_pao_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("pao", "extract", kinds=("bands",))
    )
    other_pao_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("pao", "plot", kinds=("bands",))
    )
    other_epc_extract: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("epc", "extract", kinds=("phonon-spectrum",))
    )
    other_epc_plot: OtherResultsDraft = field(
        default_factory=lambda: OtherResultsDraft("epc", "plot", kinds=("phonon-spectrum",))
    )
    epc_input: EpcInputDraft = field(default_factory=EpcInputDraft)
    nscf: NscfDraft = field(default_factory=NscfDraft)
    config_check: ConfigCheckDraft = field(default_factory=ConfigCheckDraft)
    config_apply: ConfigApplyDraft = field(default_factory=ConfigApplyDraft)
    pao_projection: PaoModelDraft = field(default_factory=PaoModelDraft)
    pao_uv: PaoModelDraft = field(default_factory=lambda: PaoModelDraft(pao=PaoDraft(acbn0=True)))
    pao_properties: PaoPropertyDraft = field(default_factory=PaoPropertyDraft)
    screen: _Screen = field(default_factory=lambda: _Screen())

    def snapshot_drafts(self) -> dict[str, object]:
        """Copy all draft state so an interrupted edit can be rolled back."""

        return {
            item.name: copy.deepcopy(getattr(self, item.name))
            for item in fields(self)
            if item.name not in _RUNTIME_CONTEXT_FIELDS
        }

    def restore_drafts(self, snapshot: dict[str, object]) -> None:
        for name, saved in snapshot.items():
            current = getattr(self, name)
            for item in fields(current):
                setattr(current, item.name, getattr(saved, item.name))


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
_RUNTIME_CONTEXT_FIELDS = frozenset({"execute", "preflight", "field_touched", "screen"})
_MENU_PROMPT_HINT = "Shortcuts: :b back, :q quit"
_MENU_BACK_TOKENS = frozenset({":b", ":back"})
_MENU_QUIT_TOKENS = frozenset({":q", ":quit"})


def _menu_command(value: str) -> str:
    lowered = value.lower()
    if lowered in _MENU_BACK_TOKENS:
        raise _MenuBack
    if lowered in _MENU_QUIT_TOKENS:
        raise _MenuQuit
    return value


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
        value = input(prompt).strip()
    except (EOFError, KeyboardInterrupt) as error:
        print()
        raise _MenuQuit from error
    return _menu_command(value)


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
    ("assembly model", ("Source PAO projection input", "Source config")),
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
        try:
            proceed = _ask_yes_no("Run this command?", default=not preflight_warnings)
        except _MenuBack:
            ctx.screen.clear_form()
            ctx.screen.clear_command()
            return None
        if not proceed:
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
            try:
                choice = screen.read()
            except _MenuBack:
                screen.clear_notice()
                return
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
                snapshot = ctx.snapshot_drafts()
                try:
                    selected_field.edit(ctx)
                except _MenuBack:
                    ctx.restore_drafts(snapshot)
                    screen.clear_notice()
                    continue
                if ctx.snapshot_drafts() != snapshot:
                    touched.add(selected_field.label)
            elif index == len(current) + 1:
                screen.clear_notice()
                screen.clear_command()
                try:
                    execute()
                except _MenuBack:
                    screen.clear_notice()
                    continue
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
        try:
            choice = ctx.screen.read()
        except _MenuBack:
            ctx.screen.clear()
            ctx.screen.clear_notice()
            if root:
                raise _MenuQuit from None
            return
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
            try:
                _run_node(item.node, ctx)
            except _MenuBack:
                ctx.screen.clear_notice()
                continue
        elif item.action is not None:
            header_set = not ctx.screen.has_header()
            if header_set:
                ctx.screen.set_header(lambda title=node.title, label=item.label: [title, label])
            snapshot = ctx.snapshot_drafts()
            try:
                try:
                    item.action(ctx)
                except _MenuBack:
                    ctx.restore_drafts(snapshot)
                    ctx.screen.clear_notice()
            finally:
                if header_set:
                    ctx.screen.clear_header()
