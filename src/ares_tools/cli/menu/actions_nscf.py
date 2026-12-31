"""Fixed-potential/NSCF input menu actions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from ares_tools.ares.config import (
    NSCF_TASKS,
)
from ares_tools.ares.input_state import load_input_state
from ares_tools.ares.kpoints import KPOINT_MODES
from ares_tools.core.errors import AresToolsError

from .actions_config import _edit_kpoints
from .actions_pao import _ask_pao_args, _pao_draft_from_source
from .engine import (
    MenuContext,
    _ask_choice,
    _ask_clearable,
    _ask_text,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _run_form,
)
from .state import KPointDraft, NscfDraft, OpticsDraft, PaoDraft
from .validators import _int_at_least, _int_in_range, _positive_float, _validate_file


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


def _format_number(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(float(value))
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


def _optics_number_text(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def _optics_draft_from_source(document: Mapping[str, object]) -> OpticsDraft:
    draft = OpticsDraft()
    optics = document.get("optics")
    if not isinstance(optics, Mapping):
        return draft
    for attribute in ("omega_max", "npoints", "broadening"):
        value = optics.get(attribute)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            setattr(draft, attribute, _optics_number_text(value))
    return draft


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
    state = None
    if draft.source:
        try:
            state = load_input_state(Path(draft.source).resolve())
        except AresToolsError as error:
            draft.source_summary = None
            draft.source_error = error.message
        else:
            draft.source_summary = state.summary()
            draft.source_error = None
    else:
        draft.source_summary = None
        draft.source_error = None
    if state is None:
        if "K-points" not in touched:
            draft.kpoints = KPointDraft()
        if "NBND (optional)" not in touched:
            draft.nbnd = None
        if "PAO settings (projection / ACBN0)" not in touched:
            draft.pao = PaoDraft()
        if "Optics settings" not in touched:
            draft.optics = OpticsDraft()
        return
    if "K-points" not in touched:
        draft.kpoints = _source_kpoint_draft(state.document, draft.task) or KPointDraft()
    if "NBND (optional)" not in touched:
        draft.nbnd = str(state.nbnd) if state.nbnd is not None else None
    if "PAO settings (projection / ACBN0)" not in touched:
        draft.pao = _pao_draft_from_source(state.pao, state.path)
    if "Optics settings" not in touched:
        draft.optics = _optics_draft_from_source(state.document)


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
