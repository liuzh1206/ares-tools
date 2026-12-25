"""PAO input menu actions."""

from __future__ import annotations

from ares_tools.ares.config import (
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
)
from ares_tools.ares.pao import PAO_PROPERTY_FLAGS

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
    _parse_pao_task_numbers,
    _validate_pao_task_numbers,
)
from .validators import _int_in_range, _positive_float, _unit_interval, _validate_file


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
