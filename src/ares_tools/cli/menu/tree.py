"""Menu tree and entry point."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from ares_tools.core.errors import EXIT_OK

from .actions_config import _action_config_apply, _action_config_check, _action_config_init
from .actions_epc import _action_epc_input
from .actions_misc import _action_help, _action_version
from .actions_nscf import _action_nscf
from .actions_pao import _action_pao_projection, _action_pao_properties, _action_pao_uv
from .actions_results import (
    _action_bands_extract,
    _action_bands_plot,
    _action_dos_extract_pdos,
    _action_dos_extract_total,
    _action_dos_plot_pdos,
    _action_dos_plot_total,
    _action_epc_extract,
    _action_epc_plot,
    _action_inspect,
    _action_optics_extract,
    _action_optics_plot,
    _action_pao_extract,
    _action_pao_plot,
)
from .actions_structure import _action_structure
from .engine import _ACTIVE_SCREEN, MenuContext, MenuItem, MenuNode, _MenuQuit, _run_node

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
