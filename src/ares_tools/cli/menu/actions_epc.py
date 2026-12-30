"""ARES-EPC input menu action."""

from __future__ import annotations

from ares_tools.ares.epc import (
    EPC_CALC_RUNS,
    EPC_CALC_TYPES,
    EPC_METHODS,
    default_epc_method,
)
from ares_tools.ares.input_state import load_input_state
from ares_tools.core.errors import AresToolsError

from .engine import (
    MenuContext,
    _ask_choice,
    _ask_clearable,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _run_form,
)
from .state import EpcInputDraft


def _sync_epc_source(draft: EpcInputDraft, ctx: MenuContext) -> None:
    ctx.field_touched.setdefault("ARES-EPC input generation", set())
    if not draft.source:
        draft.source_summary = None
        draft.source_error = None
        return
    try:
        state = load_input_state(draft.source)
    except AresToolsError as error:
        draft.source_summary = None
        draft.source_error = error.message
        return
    draft.source_summary = state.summary()
    draft.source_error = None


def _action_epc_input(ctx: MenuContext) -> None:
    draft = ctx.epc_input
    _sync_epc_source(draft, ctx)

    def edit_source(_: MenuContext) -> None:
        draft.source = _ask_clearable("Source ARES TOML (structFile)", draft.source)
        _sync_epc_source(draft, ctx)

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
