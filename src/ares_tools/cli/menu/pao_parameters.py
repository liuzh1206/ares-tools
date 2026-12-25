"""PAO property parameter editing menu."""

from __future__ import annotations

from .engine import MenuContext, MenuItem, MenuNode, _ask_choice, _ask_clearable, _ask_yes_no
from .pao_specs import _PAO_PROPERTY_PARAMETERS, _PaoPropertyParameter
from .state import PaoPropertyDraft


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
