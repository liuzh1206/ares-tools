"""PAO input menu actions."""

from __future__ import annotations

import copy
from collections.abc import Mapping
from pathlib import Path

from ares_tools.ares.config import (
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
)
from ares_tools.ares.input_state import effective_input_document, load_input_state
from ares_tools.ares.pao import PAO_PROPERTY_FLAGS, check_pao_model_source
from ares_tools.core.errors import AresToolsError

from .actions_config import _edit_kpoints
from .engine import (
    MenuContext,
    _ask_choice,
    _ask_clearable,
    _ask_text,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _run_form,
    _run_node,
)
from .pao_parameters import _PAO_PARAMETER_MENU
from .state import (
    _PAO_PROPERTY_NAME_BY_FIELD,
    PaoDraft,
    PaoModelDraft,
    PaoPropertyDraft,
    _parse_pao_task_numbers,
    _validate_pao_task_numbers,
)
from .validators import _int_in_range, _positive_float, _unit_interval, _validate_file


def _pao_number_text(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return repr(value)
    return str(value)


def _source_relative_path(value: object, source_path: Path) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = source_path.resolve().parent / path
    return str(path.resolve())


def _pao_draft_from_source(
    pao: Mapping[str, object] | None,
    source_path: Path,
    *,
    baseline: PaoDraft | None = None,
) -> PaoDraft:
    draft = copy.copy(baseline) if baseline is not None else PaoDraft()
    if not isinstance(pao, Mapping):
        return draft
    basis = pao.get("pao_basis")
    if basis in PAO_BASIS_OPTIONS:
        draft.basis = str(basis)
    threshold = pao.get("pao_threshold")
    if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
        draft.threshold = _pao_number_text(threshold)
    shift = pao.get("pao_shift")
    if shift in PAO_SHIFT_OPTIONS:
        draft.shift = str(shift)
    nspinor = pao.get("pao_nspinor")
    if isinstance(nspinor, int) and not isinstance(nspinor, bool) and nspinor in (1, 2):
        draft.nspinor = str(nspinor)
    for attribute, key in (
        ("interp", "pao_interp"),
        ("acbn0", "pao_acbn0"),
        ("eacbn0", "pao_eacbn0"),
        ("hubbard_card", "pao_hubbard_card"),
    ):
        value = pao.get(key)
        if isinstance(value, bool):
            setattr(draft, attribute, value)
    for attribute, key in (
        ("acbn0_max_iter", "pao_acbn0_max_iter"),
        ("eacbn0_max_iter", "pao_eacbn0_max_iter"),
        ("eacbn0_v_cutoff", "pao_eacbn0_v_cutoff"),
    ):
        value = pao.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            setattr(draft, attribute, _pao_number_text(value))
    restart = pao.get("pao_acbn0_restart")
    if restart in PAO_ACBN0_RESTART_OPTIONS:
        draft.acbn0_restart = str(restart)
    for attribute, key in (
        ("acbn0_restart_dir", "pao_acbn0_restart_dir"),
        ("eacbn0_pairs", "pao_eacbn0_pairs"),
    ):
        path = _source_relative_path(pao.get(key), source_path)
        if path is not None:
            setattr(draft, attribute, path)
    return draft


def _sync_pao_model_source(
    draft: PaoModelDraft,
    ctx: MenuContext,
    intent: str,
) -> None:
    run_label = (
        "Create PAO projection input" if intent == "projection" else "Create PAO U/V solve input"
    )
    touched = ctx.field_touched.setdefault(run_label, set())
    pao_label = "PAO projection settings" if intent == "projection" else "PAO U/V settings"
    baseline = PaoDraft(acbn0=True) if intent == "uv" else PaoDraft()
    if not draft.source:
        draft.source_summary = None
        draft.source_error = None
        if pao_label not in touched:
            draft.pao = baseline
        if "NBND (optional)" not in touched:
            draft.nbnd = None
        return
    try:
        state = load_input_state(draft.source)
    except AresToolsError as error:
        draft.source_summary = None
        draft.source_error = error.message
        return
    draft.source_summary = state.summary()
    draft.source_error = None
    if pao_label not in touched:
        draft.pao = _pao_draft_from_source(state.pao, state.path, baseline=baseline)
    if "NBND (optional)" not in touched:
        draft.nbnd = str(state.nbnd) if state.nbnd is not None else None


def _sync_pao_property_source(
    draft: PaoPropertyDraft,
    ctx: MenuContext,
) -> None:
    run_label = "Create PAO properties input"
    ctx.field_touched.setdefault(run_label, set())
    if not draft.source:
        draft.source_summary = None
        draft.source_error = None
        draft.source_pao_summary = None
        draft.source_line_kpoints = False
        return
    try:
        state = load_input_state(draft.source)
    except AresToolsError as error:
        draft.source_summary = None
        draft.source_error = error.message
        draft.source_pao_summary = None
        draft.source_line_kpoints = False
        return
    draft.source_summary = state.summary()
    draft.source_pao_summary = (
        _pao_draft_from_source(state.pao, state.path).summary() if state.pao else None
    )
    try:
        effective = effective_input_document(state)
    except AresToolsError:
        draft.source_line_kpoints = False
    else:
        kpoints = effective.get("kpoints")
        draft.source_line_kpoints = isinstance(kpoints, Mapping) and kpoints.get("mode") == "line"
    try:
        check_pao_model_source(state.document)
    except AresToolsError as error:
        note = error.message
        if error.hint:
            note += f" ({error.hint})"
        draft.source_error = note
    else:
        draft.source_error = None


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


def _action_pao_model(ctx: MenuContext, intent: str) -> None:
    draft = ctx.pao_projection if intent == "projection" else ctx.pao_uv
    run_label = (
        "Create PAO projection input" if intent == "projection" else "Create PAO U/V solve input"
    )
    _sync_pao_model_source(draft, ctx, intent)

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_text(
            "Source SCF input",
            default=draft.source,
            validator=_validate_file,
        )
        _sync_pao_model_source(draft, ctx, intent)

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
        run_label=run_label,
    )


def _action_pao_projection(ctx: MenuContext) -> None:
    _action_pao_model(ctx, "projection")


def _action_pao_uv(ctx: MenuContext) -> None:
    _action_pao_model(ctx, "uv")


def _action_pao_properties(ctx: MenuContext) -> None:
    draft = ctx.pao_properties
    _sync_pao_property_source(draft, ctx)

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_text(
            "Source PAO projection input",
            default=draft.source,
            validator=_validate_file,
        )
        _sync_pao_property_source(draft, ctx)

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

    def edit_kpoints(_: MenuContext) -> None:
        _edit_kpoints(
            draft.kpoints,
            modes=("line",),
            prompt="K-point mode\n  line: band path",
        )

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
        if (
            "pao_bands" in draft.tasks
            and draft.kpoints.mode is None
            and not draft.source_line_kpoints
        ):
            ctx.screen.error(
                "Band k-points are not set.",
                hint=("the source/snapshot has no line k path; choose option 3 (Band k-points)."),
            )
            return
        _execute_and_exit(ctx, draft.argv(), confirm=True, preflight=True)

    def fields() -> list[_FormField]:
        current = [
            _FormField(
                "Source PAO projection input", edit_source, required=lambda: not draft.source
            ),
            _FormField("ares-pao property tasks", edit_tasks, required=lambda: not draft.tasks),
        ]
        if "pao_bands" in draft.tasks:
            current.append(
                _FormField(
                    "Band k-points (pao_bands line path)",
                    edit_kpoints,
                    required=lambda: draft.kpoints.mode is None and not draft.source_line_kpoints,
                )
            )
        current.extend(
            [
                _FormField("Function parameters", edit_parameters),
                _FormField("Output config", edit_output),
                _FormField("Overwrite output", edit_force),
            ]
        )
        return current

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label="Create PAO properties input",
    )
