"""ares_tools: ARES 的 Python 输入输出与配置工具。"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from ares_tools.ares.artifacts import (
    inspect_payload,
    inspect_run,
    resolve_data_source,
    resolve_result_root,
)
from ares_tools.ares.config import (
    apply_fragment,
    build_derived_config,
    build_init_config,
    build_pao_config,
    check_config,
    derive_config,
    generate_pao_config,
    write_init_config,
)
from ares_tools.ares.epc import EpcInput
from ares_tools.ares.input import AresInput
from ares_tools.ares.kpoints import (
    KPOINT_MODES,
    ase_auto_path,
    build_fragment,
    parse_explicit_points,
    parse_generators,
    parse_manual_path,
    read_explicit_points,
    read_manual_path,
    render_fragment,
)
from ares_tools.ares.structure_edit import align_z, fix_atoms, supercell, vacuum
from ares_tools.ares.structures import read_structure, render_structure, write_structure
from ares_tools.core.export import render_dataset
from ares_tools.core.schemas import ColumnSpec, Dataset
from ares_tools.plotting import (
    plot_alpha2f,
    plot_bands,
    plot_dos,
    plot_epc_table,
    plot_optics,
    plot_pao_bands,
    plot_pao_dos,
    plot_pao_eps,
    plot_pao_parameterized,
    plot_pao_table,
    plot_phonon_dos,
    plot_phonon_spectrum,
    plot_phonon_thermal,
)
from ares_tools.results.bands import filter as filter_bands
from ares_tools.results.bands import read as read_bands
from ares_tools.results.bands import to_dataset as bands_to_dataset
from ares_tools.results.bands import to_wide_dataset as bands_to_wide_dataset
from ares_tools.results.dos import read_projected as read_pdos
from ares_tools.results.dos import read_total as read_dos
from ares_tools.results.dos import to_dataset as dos_to_dataset
from ares_tools.results.dos import to_wide_dataset as dos_to_wide_dataset
from ares_tools.results.epc import (
    EPC_FIXED_FILES,
    EPC_KIND_ARTIFACTS,
    EPC_PLOT_KINDS,
    read_alpha2f,
    read_phonon_dos,
    read_phonon_spectrum,
    read_phonon_thermal,
)
from ares_tools.results.epc import detect_kind as detect_epc_kind
from ares_tools.results.epc import read_dataset as read_epc_dataset
from ares_tools.results.epc import read_table as read_epc_table
from ares_tools.results.optics import read as read_optics
from ares_tools.results.optics import to_dataset as optics_to_dataset
from ares_tools.results.pao import (
    PAO_ALL_PLOT_KINDS,
    PAO_KIND_ARTIFACTS,
    PAO_PARAMETERIZED_PLOT_KINDS,
    parameterized_cond_targets,
    parameterized_linresp_targets,
    read_pao_eps,
)
from ares_tools.results.pao import detect_plot_kind as detect_pao_plot_kind
from ares_tools.results.pao import read_dataset as read_pao_dataset
from ares_tools.results.pao import read_table as read_pao_table
from ares_tools.run import AresRun, ResultReader

__version__ = "0.4.2"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line interface and return its exit code."""
    from ares_tools.cli import main as cli_main

    return cli_main(argv)


def run_menu(
    execute: Callable[[Sequence[str]], int] = main,
    *,
    preflight: Callable[[Sequence[str]], int] | None = None,
) -> int:
    """Run the numbered interactive menu with the CLI as its action runner."""

    from ares_tools.cli.menu import run

    if preflight is None and execute is main:
        preflight = main
    return run(execute=execute, preflight=preflight)


__all__ = [
    "__version__",
    "AresInput",
    "AresRun",
    "ColumnSpec",
    "Dataset",
    "EpcInput",
    "EPC_FIXED_FILES",
    "EPC_KIND_ARTIFACTS",
    "EPC_PLOT_KINDS",
    "KPOINT_MODES",
    "PAO_ALL_PLOT_KINDS",
    "PAO_KIND_ARTIFACTS",
    "PAO_PARAMETERIZED_PLOT_KINDS",
    "align_z",
    "apply_fragment",
    "ase_auto_path",
    "bands_to_dataset",
    "bands_to_wide_dataset",
    "build_fragment",
    "build_derived_config",
    "build_init_config",
    "build_pao_config",
    "check_config",
    "derive_config",
    "detect_epc_kind",
    "detect_pao_plot_kind",
    "dos_to_dataset",
    "dos_to_wide_dataset",
    "filter_bands",
    "fix_atoms",
    "generate_pao_config",
    "inspect_payload",
    "inspect_run",
    "main",
    "optics_to_dataset",
    "plot_alpha2f",
    "plot_bands",
    "plot_dos",
    "plot_epc_table",
    "plot_optics",
    "plot_pao_bands",
    "plot_pao_dos",
    "plot_pao_eps",
    "plot_pao_parameterized",
    "plot_pao_table",
    "plot_phonon_dos",
    "plot_phonon_spectrum",
    "plot_phonon_thermal",
    "parse_explicit_points",
    "parse_generators",
    "parameterized_cond_targets",
    "parameterized_linresp_targets",
    "parse_manual_path",
    "read_alpha2f",
    "read_bands",
    "read_dos",
    "read_epc_dataset",
    "read_epc_table",
    "read_optics",
    "read_pao_dataset",
    "read_pao_eps",
    "read_pao_table",
    "read_pdos",
    "read_phonon_dos",
    "read_phonon_spectrum",
    "read_phonon_thermal",
    "ResultReader",
    "read_explicit_points",
    "read_manual_path",
    "read_structure",
    "render_dataset",
    "render_fragment",
    "render_structure",
    "resolve_data_source",
    "resolve_result_root",
    "run_menu",
    "supercell",
    "vacuum",
    "write_init_config",
    "write_structure",
]
