"""命令行入口：argparse、子命令、交互菜单和退出码。

只做参数解析、交互和错误转退出码，业务逻辑放在各模块。
负责 ``arestools`` console script 的 ``main`` 入口（设计文档第 4 节）。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from ares_tools import __version__
from ares_tools.ares import vocabulary
from ares_tools.ares.artifacts import (
    RunContext,
    inspect_payload,
    inspect_run,
    resolve_data_source,
)
from ares_tools.ares.config import (
    INIT_CELL_DOFREE,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_NSPIN,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
    NSCF_TASKS,
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
    ConfigCheckReport,
    apply_fragment,
    check_config,
    derive_config,
    generate_pao_config,
    resolve_init_structure,
    source_structure_path,
    write_init_config,
)
from ares_tools.ares.epc import (
    EPC_CALC_RUNS,
    EPC_CALC_TYPES,
    EPC_METHODS,
    build_epc_input,
    default_epc_output,
)
from ares_tools.ares.kpoints import (
    KPOINT_MODES,
    ase_auto_path,
    build_fragment,
    parse_generators,
    parse_manual_path,
    read_explicit_points,
    read_manual_path,
    render_fragment,
)
from ares_tools.ares.pao import PAO_PROPERTY_FLAGS
from ares_tools.ares.structure_edit import (
    align_z,
    fix_atoms,
    parse_atom_selection,
    parse_axes,
    supercell,
    vacuum,
)
from ares_tools.ares.structures import read_structure, write_structure
from ares_tools.core.errors import (
    EXIT_INPUT,
    EXIT_USAGE,
    AresToolsError,
    FileIOError,
    InputError,
    UsageError,
)
from ares_tools.core.export import render_dataset
from ares_tools.core.fs import write_text
from ares_tools.core.schemas import ARES_REPORT_SCHEMA
from ares_tools.core.units import HARTREE_TO_EV
from ares_tools.plotting import (
    plot_alpha2f,
    plot_bands,
    plot_dos,
    plot_optics,
    plot_phonon_dos,
    plot_phonon_spectrum,
    plot_phonon_thermal,
)
from ares_tools.plotting._common import resolve_image_path
from ares_tools.results.bands import filter as filter_bands
from ares_tools.results.bands import read as read_bands
from ares_tools.results.bands import to_dataset
from ares_tools.results.bands import to_wide_dataset as to_wide_bands
from ares_tools.results.dos import read_projected as read_dos_projected
from ares_tools.results.dos import read_total as read_dos_total
from ares_tools.results.dos import to_dataset as to_dataset_dos
from ares_tools.results.dos import to_wide_dataset as to_wide_dos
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
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.optics import read as read_optics
from ares_tools.results.optics import to_dataset as optics_to_dataset
from ares_tools.results.pao import PAO_KIND_ARTIFACTS, PAO_PLOT_KINDS, read_pao_eps
from ares_tools.results.pao import detect_kind as detect_pao_kind
from ares_tools.results.pao import read_dataset as read_pao_dataset

from . import menu


def _version_text() -> str:
    return f"arestools {__version__} (ARES report schema {ARES_REPORT_SCHEMA})"


def add_run_location_options(parser: argparse.ArgumentParser) -> None:
    """Add the shared run-location options used by run-oriented subcommands."""
    parser.add_argument(
        "--dir",
        default=".",
        metavar="RUN",
        help="run directory (default: current directory)",
    )
    parser.add_argument(
        "--config",
        default=None,
        metavar="FILE",
        help="input TOML file (default: <dir>/ares.toml)",
    )
    parser.add_argument(
        "--prefix",
        default=None,
        metavar="P",
        help="override the prefix from the configuration",
    )
    parser.add_argument(
        "--outdir",
        default=None,
        metavar="DIR",
        help="override the outdir from the configuration",
    )


_PAO_TOPOLOGY_MODE_CHOICES = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_mode"]
)
_PAO_TOPOLOGY_PLANE_CHOICES = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_plane"]
)
_PAO_PROPERTY_VALUE_KEYS = (
    "pao_dos_grid",
    "pao_dos_energy",
    "pao_dos_delta",
    "pao_adaptive_alpha",
    "pao_adaptive_floor_ev",
    "pao_optics_grid",
    "pao_optics_energy",
    "pao_optics_eta_ev",
    "pao_optics_intrasmear_ev",
    "pao_optics_degauss_ev",
    "pao_jdos_smeartype",
    "pao_temperature_k",
    "pao_tau_fs",
    "pao_transport_t",
    "pao_transport_mu",
    "pao_transport_energy",
    "pao_topology_mode",
    "pao_topology_plane",
    "pao_topology_grid",
    "pao_topology_path",
    "pao_topology_search",
    "pao_topology_nocc",
    "pao_topology_k3",
    "pao_conductivity_energy",
    "pao_conductivity_delta_ev",
    "pao_fermi_surface",
    "pao_doping",
    "pao_doping_energy",
    "pao_wavefunction",
    "pao_pbands",
    "pao_atomic_proj",
    "pao_scattering",
)


def _add_pao_projection_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--pao-basis", choices=PAO_BASIS_OPTIONS, default=None)
    parser.add_argument("--pao-threshold", type=float, default=None)
    parser.add_argument("--pao-shift", choices=PAO_SHIFT_OPTIONS, default=None)
    parser.add_argument("--pao-nspinor", type=int, default=None)
    parser.add_argument("--pao-interp", action="store_true")
    parser.add_argument("--pao-output", default=None)


def _add_pao_uv_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--pao-acbn0", action="store_true")
    parser.add_argument("--pao-acbn0-max-iter", type=int, default=None)
    parser.add_argument("--pao-acbn0-tol", type=float, default=None)
    parser.add_argument("--pao-acbn0-mixing", type=float, default=None)
    parser.add_argument(
        "--pao-acbn0-restart",
        choices=PAO_ACBN0_RESTART_OPTIONS,
        default=None,
    )
    parser.add_argument("--pao-acbn0-restart-dir", default=None)
    parser.add_argument("--pao-eacbn0", action="store_true")
    parser.add_argument("--pao-eacbn0-max-iter", type=int, default=None)
    parser.add_argument("--pao-eacbn0-tol", type=float, default=None)
    parser.add_argument("--pao-eacbn0-mixing", type=float, default=None)
    parser.add_argument("--pao-eacbn0-v-cutoff", type=float, default=None)
    parser.add_argument("--pao-eacbn0-v-init", type=float, default=None)
    parser.add_argument("--pao-eacbn0-pairs", default=None)
    parser.add_argument("--pao-hubbard-card", action="store_true")


def _add_pao_property_arguments(parser: argparse.ArgumentParser) -> None:
    for field, flag in PAO_PROPERTY_FLAGS:
        parser.add_argument(
            flag,
            dest=field,
            action="store_true",
            help=f"enable {field}",
        )
    parser.add_argument("--pao-adaptive", action="store_true", help="enable adaptive broadening")
    parser.add_argument("--pao-adaptive-alpha", type=float, default=None)
    parser.add_argument("--pao-adaptive-floor-ev", type=float, default=None)
    parser.add_argument(
        "--pao-dos-grid", nargs=3, type=int, default=None, metavar=("NX", "NY", "NZ")
    )
    parser.add_argument(
        "--pao-dos-energy", nargs=3, type=float, default=None, metavar=("EMIN", "EMAX", "N")
    )
    parser.add_argument("--pao-dos-delta", type=float, default=None)
    parser.add_argument(
        "--pao-optics-grid", nargs=3, type=int, default=None, metavar=("NX", "NY", "NZ")
    )
    parser.add_argument(
        "--pao-optics-energy", nargs=3, type=float, default=None, metavar=("EMIN", "EMAX", "N")
    )
    parser.add_argument("--pao-optics-eta-ev", type=float, default=None)
    parser.add_argument("--pao-optics-intrasmear-ev", type=float, default=None)
    parser.add_argument("--pao-optics-degauss-ev", type=float, default=None)
    parser.add_argument(
        "--pao-jdos-smeartype",
        choices=("gauss", "lorentz"),
        default=None,
    )
    parser.add_argument("--pao-temperature-k", type=float, default=None)
    parser.add_argument("--pao-tau-fs", type=float, default=None)
    parser.add_argument(
        "--pao-transport-t", nargs=3, type=float, default=None, metavar=("LOW", "HIGH", "N")
    )
    parser.add_argument(
        "--pao-transport-mu", nargs=3, type=float, default=None, metavar=("LOW", "HIGH", "N")
    )
    parser.add_argument(
        "--pao-transport-energy", nargs=3, type=float, default=None, metavar=("EMIN", "EMAX", "N")
    )
    parser.add_argument("--pao-topology-mode", choices=_PAO_TOPOLOGY_MODE_CHOICES, default=None)
    parser.add_argument("--pao-topology-plane", choices=_PAO_TOPOLOGY_PLANE_CHOICES, default=None)
    parser.add_argument(
        "--pao-topology-grid", nargs=2, type=int, default=None, metavar=("N1", "N2")
    )
    parser.add_argument("--pao-topology-path", default=None)
    parser.add_argument(
        "--pao-topology-search", nargs=3, type=int, default=None, metavar=("N1", "N2", "N3")
    )
    parser.add_argument("--pao-topology-nocc", type=int, default=None)
    parser.add_argument("--pao-topology-k3", type=float, default=None)
    parser.add_argument(
        "--pao-conductivity-energy",
        nargs=3,
        type=float,
        default=None,
        metavar=("EMIN", "EMAX", "N"),
    )
    parser.add_argument("--pao-conductivity-delta-ev", type=float, default=None)
    parser.add_argument(
        "--pao-fermi-surface", nargs=2, type=float, default=None, metavar=("DOWN", "UP")
    )
    parser.add_argument("--pao-doping", nargs="+", type=float, default=None, metavar="CM3")
    parser.add_argument(
        "--pao-doping-energy", nargs=3, type=float, default=None, metavar=("EMIN", "EMAX", "N")
    )
    parser.add_argument("--pao-wavefunction", default=None)
    parser.add_argument("--pao-pbands", default=None)
    parser.add_argument("--pao-atomic-proj", default=None)
    parser.add_argument("--pao-scattering", default=None)


def _pao_model_options(args: argparse.Namespace) -> dict[str, Any]:
    pao_options = {
        f"pao_{key}": getattr(args, f"pao_{key}")
        for key in (
            "basis",
            "threshold",
            "shift",
            "nspinor",
            "output",
            "acbn0_max_iter",
            "acbn0_tol",
            "acbn0_mixing",
            "acbn0_restart",
            "acbn0_restart_dir",
            "eacbn0_max_iter",
            "eacbn0_tol",
            "eacbn0_mixing",
            "eacbn0_v_cutoff",
            "eacbn0_v_init",
            "eacbn0_pairs",
        )
        if getattr(args, f"pao_{key}", None) is not None
    }
    for key in ("interp", "acbn0", "eacbn0", "hubbard_card"):
        if getattr(args, f"pao_{key}", False):
            pao_options[f"pao_{key}"] = True
    return pao_options


def _pao_property_overrides(args: argparse.Namespace) -> dict[str, Any]:
    overrides = {field: True for field, _flag in PAO_PROPERTY_FLAGS if getattr(args, field, False)}
    if getattr(args, "pao_adaptive", False):
        overrides["pao_adaptive"] = True
    for key in _PAO_PROPERTY_VALUE_KEYS:
        value = getattr(args, key, None)
        if value is not None:
            overrides[key] = value
    return overrides


def _add_kpoint_generation_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--grid",
        type=int,
        nargs=3,
        metavar=("NX", "NY", "NZ"),
        help="automatic grid dimensions (with --kpoints automatic)",
    )
    parser.add_argument(
        "--spacing",
        type=float,
        metavar="VAL",
        help="target reciprocal spacing (with --kpoints spacing)",
    )
    parser.add_argument(
        "--generators",
        metavar="TEXT",
        help="generating matrix rows separated by semicolons (with --kpoints reduced)",
    )
    parser.add_argument(
        "--points",
        metavar="FILE",
        help="explicit k-point file (with --kpoints explicit)",
    )
    parser.add_argument(
        "--shift",
        type=float,
        nargs=3,
        metavar=("SX", "SY", "SZ"),
        help="k-point shift (automatic/spacing: 0/1; reduced: finite)",
    )
    parser.add_argument(
        "--path",
        metavar="TEXT",
        help="manual k-point path: label:x,y,z;x,y,z (with --kpoints line)",
    )
    parser.add_argument(
        "--path-file",
        metavar="FILE",
        help="manual k-point path file, one node per line (with --kpoints line)",
    )
    parser.add_argument(
        "--npoints",
        type=int,
        metavar="N",
        help="intervals per line segment (with --kpoints line)",
    )
    parser.add_argument(
        "--auto-path",
        action="store_true",
        help="derive a line path with ASE (with --kpoints line)",
    )
    parser.add_argument(
        "--pbc",
        type=int,
        nargs=3,
        metavar=("PX", "PY", "PZ"),
        default=None,
        help=(
            "periodic boundary conditions for cell axes a b c: 1=periodic, 0=isolated; "
            "only with --auto-path (default: 1 1 1; 2D sheet: 1 1 0)"
        ),
    )


def _register_subcommands(subparsers: argparse._SubParsersAction) -> None:
    """Register subcommands; later tasks add their parsers here."""

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="inspect an ARES run directory and report",
        description="Inspect an ARES run directory, its report, and declared artifacts.",
    )
    add_run_location_options(inspect_parser)
    inspect_parser.add_argument(
        "--json",
        action="store_true",
        help="print the stable JSON schema 1 output",
    )
    inspect_parser.set_defaults(handler=_handle_inspect)

    bands_parser = subparsers.add_parser(
        "bands",
        help="extract band energies and eigenvalues",
        description="Band-structure and eigenvalue extraction commands.",
    )
    bands_subparsers = bands_parser.add_subparsers(
        dest="bands_command",
        metavar="ACTION",
        required=True,
    )
    extract_parser = bands_subparsers.add_parser(
        "extract",
        help="extract eigenvalues/bands to CSV, TSV, or JSON",
        description="Extract an ARES eigen or band table with optional filters.",
    )
    add_run_location_options(extract_parser)
    extract_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit eigen/bands file (last-resort override)",
    )
    extract_parser.add_argument(
        "--spin",
        choices=("all", "up", "down"),
        default="all",
        help="spin filter (default: all)",
    )
    extract_parser.add_argument(
        "--band-range",
        type=int,
        nargs=2,
        metavar=("MIN", "MAX"),
        help="inclusive 1-based band index range",
    )
    extract_parser.add_argument(
        "--energy-window",
        type=float,
        nargs=2,
        metavar=("MIN", "MAX"),
        help="inclusive energy window; requires --energy-unit",
    )
    extract_parser.add_argument(
        "--energy-unit",
        choices=("ha", "ev"),
        help="unit for --energy-window",
    )
    extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "dat", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    extract_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help=("output file (default: stdout; with --format dat, <prefix>.arestools.band.dat)"),
    )
    extract_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    extract_parser.add_argument(
        "--wide",
        action="store_true",
        help="emit one row per k point with one column per band",
    )
    extract_parser.add_argument(
        "--relative-to-fermi",
        action="store_true",
        help="subtract scalar Fermi energy; requires --wide",
    )
    extract_parser.set_defaults(handler=_handle_bands_extract)

    bands_plot_parser = bands_subparsers.add_parser(
        "plot",
        help="plot an ARES bands/eigen table",
        description="Plot ARES bands or eigenvalue data to an image file.",
    )
    add_run_location_options(bands_plot_parser)
    bands_plot_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit eigen/bands file (last-resort override)",
    )
    bands_plot_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="IMAGE",
        help="output image (default: bands.png)",
    )
    bands_plot_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output image",
    )
    bands_plot_parser.add_argument(
        "--energy-window",
        nargs=2,
        type=float,
        metavar=("MIN", "MAX"),
        default=None,
        help=(
            "inclusive visible energy window in eV; relative to E_F when available, "
            "otherwise absolute"
        ),
    )
    bands_plot_parser.add_argument(
        "--show",
        action="store_true",
        help="display the figure when a display backend is available",
    )
    bands_plot_parser.set_defaults(handler=_handle_bands_plot)

    dos_parser = subparsers.add_parser(
        "dos",
        help="extract total and projected density of states",
        description="Density-of-states extraction commands.",
    )
    dos_subparsers = dos_parser.add_subparsers(
        dest="dos_command",
        metavar="ACTION",
        required=True,
    )
    dos_extract_parser = dos_subparsers.add_parser(
        "extract",
        help="extract total DOS or PDOS to CSV, TSV, or JSON",
        description="Extract ARES DOS or PDOS data with optional spin selection.",
    )
    add_run_location_options(dos_extract_parser)
    dos_extract_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit DOS/PDOS file (last-resort override)",
    )
    dos_extract_parser.add_argument(
        "--kind",
        choices=("total", "pdos"),
        default="total",
        help="DOS kind to extract (default: total)",
    )
    dos_extract_parser.add_argument(
        "--spin",
        choices=("all", "up", "down"),
        default="all",
        help="spin selection (default: all; up/down require spin-polarized data)",
    )
    dos_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "dat", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    dos_extract_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help=(
            "output file (default: stdout; with --format dat, <prefix>.arestools.<dos|pdos>.dat)"
        ),
    )
    dos_extract_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    dos_extract_parser.add_argument(
        "--wide",
        action="store_true",
        help="emit one row per energy with one column per DOS/channel",
    )
    dos_extract_parser.add_argument(
        "--relative-to-fermi",
        action="store_true",
        help="subtract scalar Fermi energy; requires --wide",
    )
    dos_extract_parser.set_defaults(handler=_handle_dos_extract)

    dos_plot_parser = dos_subparsers.add_parser(
        "plot",
        help="plot total DOS or PDOS",
        description="Plot ARES DOS or PDOS data to an image file.",
    )
    add_run_location_options(dos_plot_parser)
    dos_plot_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit DOS/PDOS file (last-resort override)",
    )
    dos_plot_parser.add_argument(
        "--kind",
        choices=("total", "pdos"),
        default="total",
        help="DOS kind to plot (default: total)",
    )
    dos_plot_parser.add_argument(
        "--energy-window",
        type=float,
        nargs=2,
        metavar=("MIN", "MAX"),
        help="inclusive energy window; requires --energy-unit",
    )
    dos_plot_parser.add_argument(
        "--energy-unit",
        choices=("ha", "ev"),
        help="unit for --energy-window",
    )
    dos_plot_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="IMAGE",
        help="output image (default: dos.png)",
    )
    dos_plot_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output image",
    )
    dos_plot_parser.add_argument(
        "--show",
        action="store_true",
        help="display the figure when a display backend is available",
    )
    dos_plot_parser.set_defaults(handler=_handle_dos_plot)

    optics_parser = subparsers.add_parser(
        "optics",
        help="extract or plot native ARES optics results",
        description="Native ARES optics extraction and plotting commands.",
    )
    optics_subparsers = optics_parser.add_subparsers(
        dest="optics_command",
        metavar="ACTION",
        required=True,
    )
    optics_extract_parser = optics_subparsers.add_parser(
        "extract",
        help="extract an ARES optics table to CSV, TSV, or JSON",
        description="Extract the 13-column native ARES optics table.",
    )
    add_run_location_options(optics_extract_parser)
    optics_extract_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit optics file (last-resort override)",
    )
    optics_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    optics_extract_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output file (default: stdout)",
    )
    optics_extract_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    optics_extract_parser.set_defaults(handler=_handle_optics_extract)

    optics_plot_parser = optics_subparsers.add_parser(
        "plot",
        help="plot native ARES optics components",
        description="Plot a native ARES optics table to an image file.",
    )
    add_run_location_options(optics_plot_parser)
    optics_plot_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit optics file (last-resort override)",
    )
    optics_plot_parser.add_argument(
        "--component",
        choices=("all", *OPTICS_COMPONENTS),
        default="all",
        help="dielectric component to plot (default: all)",
    )
    optics_plot_parser.add_argument(
        "--part",
        choices=("real", "imag", "both"),
        default="both",
        help="real part, imaginary part, or both (default: both)",
    )
    optics_plot_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="IMAGE",
        help="output image (default: optics.png)",
    )
    optics_plot_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output image",
    )
    optics_plot_parser.add_argument(
        "--show",
        action="store_true",
        help="display the figure when a display backend is available",
    )
    optics_plot_parser.set_defaults(handler=_handle_optics_plot)

    epc_parser = subparsers.add_parser(
        "epc",
        help="generate ARES-EPC inputs or postprocess its results",
        description=(
            "Generate ARES-EPC control inputs or extract/plot results written by ARES-EPC."
        ),
    )
    epc_subparsers = epc_parser.add_subparsers(
        dest="epc_command",
        metavar="ACTION",
        required=True,
    )
    epc_extract_parser = epc_subparsers.add_parser(
        "extract",
        help="extract an EPC result to CSV, TSV, or JSON",
        description="Extract a text or YAML result written by ARES-EPC.",
    )
    epc_extract_parser.add_argument(
        "--dir",
        default=".",
        metavar="RUN",
        help="EPC result directory (default: current directory)",
    )
    epc_extract_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit EPC result file (last-resort override)",
    )
    epc_extract_parser.add_argument(
        "--kind",
        choices=tuple(EPC_KIND_ARTIFACTS),
        default=None,
        help="EPC result kind (required without --file)",
    )
    epc_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    epc_extract_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output file (default: stdout)",
    )
    epc_extract_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    epc_extract_parser.set_defaults(handler=_handle_epc_extract)

    epc_plot_parser = epc_subparsers.add_parser(
        "plot",
        help="plot EPC phonon, thermal, or alpha2F results",
        description="Plot a supported text or YAML result written by ARES-EPC.",
    )
    epc_plot_parser.add_argument(
        "--dir",
        default=".",
        metavar="RUN",
        help="EPC result directory (default: current directory)",
    )
    epc_plot_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit EPC result file (last-resort override)",
    )
    epc_plot_parser.add_argument(
        "--kind",
        choices=EPC_PLOT_KINDS,
        default=None,
        help="EPC result kind (required without --file)",
    )
    epc_plot_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="IMAGE",
        help="output image (default: epc_<kind>.png)",
    )
    epc_plot_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output image",
    )
    epc_plot_parser.add_argument(
        "--show",
        action="store_true",
        help="display the figure when a display backend is available",
    )
    epc_plot_parser.set_defaults(handler=_handle_epc_plot)

    epc_input_parser = epc_subparsers.add_parser(
        "input",
        help="generate an ARES-EPC control input",
        description="Generate an ARES-EPC elph/phonon/superconductor input file.",
    )
    epc_input_parser.add_argument(
        "--from",
        dest="source",
        default=None,
        metavar="SCF",
        help="ARES TOML input used as structFile (phonon/elph only)",
    )
    epc_input_parser.add_argument(
        "--calc-type",
        choices=EPC_CALC_TYPES,
        default="phonon",
        help="ARES-EPC calculation type (default: phonon)",
    )
    epc_input_parser.add_argument(
        "--calc-method",
        choices=tuple(
            dict.fromkeys(method for methods in EPC_METHODS.values() for method in methods)
        ),
        default=None,
        help="calculation method (default: nondiagonal for phonon/elph, MAD for superconductor)",
    )
    epc_input_parser.add_argument(
        "--calc-run",
        choices=EPC_CALC_RUNS,
        default=None,
        help="run stage for phonon/elph (default: preprocess)",
    )
    epc_input_parser.add_argument(
        "--qmesh",
        nargs=3,
        type=int,
        metavar=("NX", "NY", "NZ"),
        default=None,
        help="q mesh for nondiagonal phonon/elph",
    )
    epc_input_parser.add_argument(
        "--kmesh",
        nargs=3,
        type=int,
        metavar=("NX", "NY", "NZ"),
        default=None,
        help="k mesh for elph",
    )
    epc_input_parser.add_argument(
        "--supermatrix",
        nargs=9,
        type=int,
        metavar=("M11", "M12", "M13", "M21", "M22", "M23", "M31", "M32", "M33"),
        default=None,
        help="9 integers for a diagonal superMatrix",
    )
    epc_input_parser.add_argument(
        "--set",
        dest="epc_set",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="set one additional ARES-EPC key (repeatable)",
    )
    epc_input_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output input file (default: phonon.in/elph.in/superconduct.in)",
    )
    epc_input_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    epc_input_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate without writing the input file",
    )
    epc_input_parser.set_defaults(handler=_handle_epc_input)

    config_parser = subparsers.add_parser(
        "config",
        help="generate and manage ARES input configurations",
        description="ARES configuration generation and maintenance commands.",
    )
    config_subparsers = config_parser.add_subparsers(
        dest="config_command",
        metavar="ACTION",
        required=True,
    )
    init_parser = config_subparsers.add_parser(
        "init",
        help="write a minimal self-contained task configuration",
        description="Generate a minimal scf/relax/vc-relax/md configuration from ares.cell.",
    )
    init_parser.add_argument(
        "--task",
        required=True,
        choices=INIT_TASKS,
        help="self-contained task to generate",
    )
    init_parser.add_argument(
        "--structure",
        default=None,
        metavar="FILE",
        help="input ares.cell structure (default: ./ares.cell, or a final structure from --outdir)",
    )
    init_parser.add_argument(
        "--kpoints",
        required=True,
        metavar="FILE_OR_MODE",
        help=(
            "k-point fragment FILE or mode; modes: gamma, automatic, "
            "spacing, reduced, explicit, line"
        ),
    )
    _add_kpoint_generation_arguments(init_parser)
    init_parser.add_argument(
        "--species",
        action="append",
        default=[],
        metavar="LABEL:PSEUDO",
        help="species to pseudopotential mapping (optional; default LABEL.upf)",
    )
    init_parser.add_argument(
        "--pseudo-dir",
        default=".",
        metavar="DIR",
        help="pseudopotential directory recorded in PPDIR (default: .)",
    )
    init_parser.add_argument(
        "--nspin",
        type=int,
        choices=INIT_NSPIN,
        default=None,
        help="NSPIN value (1, 2, or 4)",
    )
    init_parser.add_argument(
        "--lspinorb",
        action="store_true",
        help="enable spin-orbit coupling (requires --nspin 4)",
    )
    init_parser.add_argument(
        "--starting-magnetization",
        action="append",
        default=[],
        metavar="LABEL:VALUE",
        help="initial species magnetization (repeatable)",
    )
    init_parser.add_argument(
        "--spin-angle",
        action="append",
        default=[],
        metavar="LABEL:ANGLE1:ANGLE2",
        help="initial species spin direction in degrees (repeatable; requires --nspin 4)",
    )
    init_parser.add_argument(
        "--input-dft",
        default=None,
        metavar="VALUE",
        help="functional name, numeric code, or exchange,correlation numeric pair",
    )
    init_parser.add_argument(
        "--xc-backend",
        choices=INIT_XC_BACKENDS,
        default=None,
        help="XC backend selector",
    )
    init_parser.add_argument(
        "--vdw-correction",
        choices=INIT_VDW_RECIPES,
        default="none",
        help="vdW correction recipe (default: none; omitted from the template)",
    )
    init_parser.add_argument(
        "--hubbard",
        action="append",
        default=[],
        metavar="SPECIES:ORBITAL:U[:J]",
        help="species-selected Hubbard entry (repeatable)",
    )
    init_parser.add_argument(
        "--hubbard-atom",
        action="append",
        default=[],
        metavar="ATOM:ORBITAL:U[:J]",
        help="atom-selected Hubbard entry (repeatable, 1-based atom)",
    )
    init_parser.add_argument(
        "--dftu-formulation",
        choices=INIT_DFTU_FORMULATIONS,
        default=None,
        help="DFT+U formulation",
    )
    init_parser.add_argument(
        "--dftu-projector",
        choices=INIT_DFTU_PROJECTORS,
        default=None,
        help="DFT+U projector",
    )
    init_parser.add_argument(
        "--v-pairs",
        default=None,
        metavar="FILE",
        help="VPAIRS file; requires at least one Hubbard entry",
    )
    init_parser.add_argument(
        "--ecut",
        type=float,
        default=None,
        metavar="VALUE",
        help="explicit ECUT in Hartree",
    )
    init_parser.add_argument(
        "--erho",
        type=float,
        default=None,
        metavar="VALUE",
        help="explicit ERHO in Hartree",
    )
    init_parser.add_argument(
        "--fft-grid",
        type=int,
        nargs=3,
        metavar=("N1", "N2", "N3"),
        help="explicit FFT grid dimensions",
    )
    init_parser.add_argument(
        "--cell-dofree",
        choices=INIT_CELL_DOFREE,
        default=None,
        help="vc-relax lattice degrees of freedom",
    )
    init_parser.add_argument(
        "--prefix",
        default=None,
        metavar="P",
        help="PREFIX override",
    )
    init_parser.add_argument(
        "--outdir",
        default=None,
        metavar="DIR",
        help=(
            "OUTDIR value (default: out); when given without --structure, "
            "select a final structure from this directory"
        ),
    )
    init_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output configuration file (default: <task>.toml)",
    )
    init_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    init_parser.set_defaults(handler=_handle_config_init)

    check_parser = config_subparsers.add_parser(
        "check",
        help="check an ARES TOML configuration locally",
        description="Check TOML, vocabulary, required fields and documented numeric rules.",
    )
    check_parser.add_argument(
        "file",
        nargs="?",
        default="ares.toml",
        metavar="FILE",
        help="configuration file to check (default: ares.toml)",
    )
    check_parser.add_argument(
        "--json",
        action="store_true",
        help="write the stable check report as JSON",
    )
    check_parser.set_defaults(handler=_handle_config_check)

    apply_parser = config_subparsers.add_parser(
        "apply",
        help="merge a simple top-level section fragment into an ARES configuration",
        description="Apply a TOML fragment to an existing ARES config file.",
    )
    apply_parser.add_argument(
        "--target",
        required=True,
        metavar="FILE",
        help="existing ARES TOML file to update",
    )
    apply_parser.add_argument(
        "--fragment",
        required=True,
        metavar="FILE",
        help="fragment containing one or more simple top-level sections",
    )
    apply_parser.add_argument(
        "--replace",
        action="store_true",
        help="replace an existing simple top-level section",
    )
    apply_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the unified diff without writing or backing up",
    )
    apply_parser.set_defaults(handler=_handle_config_apply)

    nscf_parser = subparsers.add_parser(
        "nscf",
        help="generate an NSCF or fixed-potential input from a matched SCF source",
        description="Generate NSCF, bands, DOS/PDOS or optics input from an SCF source.",
    )
    nscf_parser.add_argument(
        "--from",
        dest="source",
        required=True,
        metavar="SCF",
        help="existing SCF input",
    )
    nscf_parser.add_argument(
        "--task",
        choices=NSCF_TASKS,
        default="nscf",
        help="fixed-potential calculation type (default: nscf)",
    )
    nscf_parser.add_argument(
        "--kpoints",
        dest="kpoints_path",
        default=None,
        metavar="FILE_OR_MODE",
        help=(
            "k-point fragment FILE or mode; modes: gamma, automatic, spacing, "
            "reduced, explicit, line (bands need line or explicit; other tasks accept any mode)"
        ),
    )
    _add_kpoint_generation_arguments(nscf_parser)
    nscf_parser.add_argument(
        "--nbnd",
        type=int,
        default=None,
        metavar="N",
        help="explicit NBND for the NSCF input; omitted inherits the SCF value",
    )
    nscf_parser.add_argument(
        "--attach-pao",
        action="store_true",
        help="attach a PAO projection block to the NSCF input",
    )
    _add_pao_projection_arguments(nscf_parser)
    _add_pao_uv_arguments(nscf_parser)
    nscf_parser.add_argument(
        "--optics-file",
        dest="optics_path",
        default=None,
        metavar="FILE",
        help="optics fragment file containing exactly one [OPT] section (optics only)",
    )
    nscf_parser.add_argument(
        "--optics-omega-max",
        type=float,
        default=None,
        help="optics frequency upper bound in Hartree (optics only)",
    )
    nscf_parser.add_argument(
        "--optics-npoints",
        type=int,
        default=None,
        help="optics frequency grid points (optics only)",
    )
    nscf_parser.add_argument(
        "--optics-broadening",
        type=float,
        default=None,
        help="optics broadening in Hartree (optics only)",
    )
    nscf_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output configuration file (default: <task>.toml)",
    )
    nscf_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    nscf_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate and print warnings without writing the output file",
    )
    nscf_parser.set_defaults(handler=_handle_nscf)

    pao_parser = subparsers.add_parser(
        "pao",
        help="generate PAO inputs or postprocess ares-pao text results",
        description=(
            "Generate the three PAO input stages without running ARES, or extract/plot "
            "text results written by ares-pao."
        ),
    )
    pao_subparsers = pao_parser.add_subparsers(
        dest="pao_command",
        metavar="STAGE|ACTION",
        required=True,
    )
    for intent, help_text, default_output in (
        (
            "projection",
            "generate the PAO projection input from an SCF input",
            "pao_projection.toml",
        ),
        ("uv", "generate the PAO U/V iterative-solve input from an SCF input", "pao_uv.toml"),
    ):
        pao_stage_parser = pao_subparsers.add_parser(
            intent,
            help=help_text,
            description=help_text,
        )
        pao_stage_parser.add_argument(
            "--from",
            dest="source",
            required=True,
            metavar="SCF",
            help="existing SCF input used as the PAO source",
        )
        _add_pao_projection_arguments(pao_stage_parser)
        if intent == "uv":
            _add_pao_uv_arguments(pao_stage_parser)
        pao_stage_parser.add_argument(
            "-o",
            "--output",
            default=default_output,
            metavar="FILE",
            help="output configuration file",
        )
        pao_stage_parser.add_argument(
            "--nbnd",
            type=int,
            default=None,
            metavar="N",
            help="explicit NBND for the PAO model target",
        )
        pao_stage_parser.add_argument(
            "--force",
            action="store_true",
            help="replace an existing output file",
        )
        pao_stage_parser.add_argument(
            "--dry-run",
            action="store_true",
            help="validate and print warnings without writing the output file",
        )
        pao_stage_parser.set_defaults(handler=_handle_pao_model, pao_intent=intent)

    pao_properties_parser = pao_subparsers.add_parser(
        "properties",
        help="generate PAO property input from a projection input",
        description=(
            "Read the PAO projection input and generate a property calculation input "
            "for the standalone ares-pao program."
        ),
    )
    pao_properties_parser.add_argument(
        "--from",
        dest="source",
        required=True,
        metavar="PROJECTION",
        help="existing PAO projection input with calculation = pao and pao_mode = run",
    )
    pao_properties_parser.add_argument(
        "-o",
        "--output",
        default="pao_properties.toml",
        metavar="FILE",
        help="output configuration file",
    )
    pao_properties_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    pao_properties_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="validate and print warnings without writing the output file",
    )
    _add_pao_property_arguments(pao_properties_parser)
    pao_properties_parser.set_defaults(handler=_handle_pao_properties)

    pao_extract_parser = pao_subparsers.add_parser(
        "extract",
        help="extract a PAO text result to CSV, TSV, or JSON",
        description="Extract a text result table written by ares-pao.",
    )
    add_run_location_options(pao_extract_parser)
    pao_extract_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit PAO result file (last-resort override)",
    )
    pao_extract_parser.add_argument(
        "--kind",
        choices=tuple(PAO_KIND_ARTIFACTS),
        default=None,
        help="PAO result kind (required for directory lookup)",
    )
    pao_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "json"),
        default="csv",
        help="output format (default: csv)",
    )
    pao_extract_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="FILE",
        help="output file (default: stdout)",
    )
    pao_extract_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    pao_extract_parser.set_defaults(handler=_handle_pao_extract)

    pao_plot_parser = pao_subparsers.add_parser(
        "plot",
        help="plot PAO bands, DOS, or dielectric results",
        description="Plot a text result table written by ares-pao.",
    )
    add_run_location_options(pao_plot_parser)
    pao_plot_parser.add_argument(
        "--file",
        default=None,
        metavar="FILE",
        help="explicit PAO result file (last-resort override)",
    )
    pao_plot_parser.add_argument(
        "--kind",
        choices=PAO_PLOT_KINDS,
        default=None,
        help="PAO result kind (required for directory lookup)",
    )
    pao_plot_parser.add_argument(
        "--component",
        choices=("all", *OPTICS_COMPONENTS),
        default="all",
        help="dielectric component to plot for eps results (default: all)",
    )
    pao_plot_parser.add_argument(
        "--part",
        choices=("real", "imag", "both"),
        default="both",
        help="dielectric real/imag part for eps results (default: both)",
    )
    pao_plot_parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="IMAGE",
        help="output image (default: pao_<kind>.png)",
    )
    pao_plot_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output image",
    )
    pao_plot_parser.add_argument(
        "--show",
        action="store_true",
        help="display the figure when a display backend is available",
    )
    pao_plot_parser.set_defaults(handler=_handle_pao_plot)

    structure_parser = subparsers.add_parser(
        "structure",
        help="edit ares.cell structures",
        description="Read, transform and write ares.cell structures.",
    )
    structure_subparsers = structure_parser.add_subparsers(
        dest="structure_command",
        metavar="ACTION",
        required=True,
    )

    def add_structure_io(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("input", metavar="INPUT", help="input ares.cell structure")
        parser.add_argument(
            "-o",
            "--output",
            required=True,
            metavar="FILE",
            help="output ares.cell structure",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="replace an existing output file",
        )
        parser.set_defaults(handler=_handle_structure)

    supercell_parser = structure_subparsers.add_parser(
        "supercell",
        help="build an integer supercell",
    )
    add_structure_io(supercell_parser)
    supercell_parser.add_argument(
        "--repeat",
        nargs=3,
        type=int,
        required=True,
        metavar=("NX", "NY", "NZ"),
        help="integer repetitions along the three cell vectors",
    )

    fix_parser = structure_subparsers.add_parser(
        "fix",
        help="fix selected atoms along chosen directions",
    )
    add_structure_io(fix_parser)
    fix_parser.add_argument(
        "--atoms",
        required=True,
        metavar="SELECTION",
        help="1-based atom indices or ranges, for example 1-3,5",
    )
    fix_parser.add_argument(
        "--axes",
        default="xyz",
        metavar="XYZ",
        help="directions to fix: any combination of x, y, z (default: xyz)",
    )

    vacuum_parser = structure_subparsers.add_parser(
        "vacuum",
        help="add vacuum along a cell axis and center the atoms",
    )
    add_structure_io(vacuum_parser)
    vacuum_parser.add_argument(
        "--thickness",
        type=float,
        required=True,
        metavar="ANGSTROM",
        help="vacuum thickness added on each side, in Angstrom",
    )
    vacuum_parser.add_argument(
        "--axis",
        choices=("a", "b", "c"),
        default="c",
        help="cell axis for the vacuum layer (default: c)",
    )

    align_parser = structure_subparsers.add_parser(
        "align-z",
        help="center a 2D structure along the c axis",
    )
    add_structure_io(align_parser)

    kpoints_parser = subparsers.add_parser(
        "kpoints",
        help="generate ARES k-point fragments",
        description="Generate ARES [KPTS] fragments from explicit sampling choices.",
    )
    kpoints_subparsers = kpoints_parser.add_subparsers(
        dest="kpoints_command",
        metavar="ACTION",
        required=True,
    )
    generate_parser = kpoints_subparsers.add_parser(
        "generate",
        help="generate a [KPTS] fragment",
        description="Generate one ARES k-point sampling fragment.",
    )
    generate_parser.add_argument(
        "--mode",
        choices=KPOINT_MODES,
        required=True,
        help="k-point sampling mode",
    )
    generate_parser.add_argument(
        "--grid",
        type=int,
        nargs=3,
        metavar=("NX", "NY", "NZ"),
        help="automatic grid dimensions",
    )
    generate_parser.add_argument(
        "--spacing",
        type=float,
        metavar="VAL",
        help="target reciprocal spacing for spacing mode",
    )
    generate_parser.add_argument(
        "--generators",
        metavar="TEXT",
        help="three rows of a 3x3 generating matrix, separated by semicolons",
    )
    generate_parser.add_argument(
        "--points",
        metavar="FILE",
        help="explicit point file (kx ky kz weight per line)",
    )
    generate_parser.add_argument(
        "--shift",
        type=float,
        nargs=3,
        metavar=("SX", "SY", "SZ"),
        help="k-point shift (0/1 for automatic/spacing, finite values for reduced)",
    )
    generate_parser.add_argument(
        "--path",
        metavar="TEXT",
        help="manual line path: label:x,y,z;x,y,z",
    )
    generate_parser.add_argument(
        "--path-file",
        metavar="FILE",
        help="manual line path file, one node per line",
    )
    generate_parser.add_argument(
        "--npoints",
        type=int,
        metavar="N",
        help="intervals per line segment",
    )
    generate_parser.add_argument(
        "--auto-path",
        action="store_true",
        help="derive a line path with ASE for --mode line",
    )
    generate_parser.add_argument(
        "--structure",
        metavar="FILE",
        help="ares.cell structure used by --auto-path",
    )
    generate_parser.add_argument(
        "--pbc",
        type=int,
        nargs=3,
        metavar=("PX", "PY", "PZ"),
        default=[1, 1, 1],
        help=(
            "periodic boundary conditions for cell axes a b c: 1=periodic, 0=isolated; "
            "only with --auto-path (default: 1 1 1; 2D sheet: 1 1 0)"
        ),
    )
    generate_parser.add_argument(
        "-o",
        "--output",
        default="-",
        metavar="FILE",
        help="output fragment file (default: - for stdout)",
    )
    generate_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    generate_parser.set_defaults(handler=_handle_kpoints_generate)


def _inspect_text(context: RunContext) -> str:
    def scalar(value: object) -> str:
        if value is None:
            return "unavailable"
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    lines = [
        f"directory: {context.directory}",
        f"config: {context.config}",
        f"report: {context.report}",
        f"calculation: {context.calculation}",
        f"status: {context.status}",
        f"converged: {scalar(context.converged)}",
        f"prefix: {context.prefix}",
        f"outdir: {context.outdir}",
        f"nkpoints: {scalar(context.nkpoints)}",
        f"nbands: {scalar(context.nbands)}",
        f"nspin: {scalar(context.nspin)}",
    ]
    if context.artifacts:
        lines.append("artifacts:")
        for artifact in context.artifacts:
            state = "exists" if artifact.exists else "missing"
            lines.append(f"  {artifact.kind} {state} {artifact.path}")
    else:
        lines.append("artifacts: (none)")
    return "\n".join(lines)


def _handle_inspect(args: argparse.Namespace) -> int:
    context = inspect_run(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
    )
    if args.json:
        print(json.dumps(inspect_payload(context), indent=2, ensure_ascii=False))
    else:
        print(_inspect_text(context))
    return 0


def _spin_label(spin: int) -> str:
    if spin == 1:
        return "up"
    if spin == 2:
        return "down"
    return f"spin{spin}"


def _extract_output_targets(
    args: argparse.Namespace,
    prefix: str,
    kind: str,
    spins: Sequence[int],
) -> list[tuple[int | None, str | None, Path | None]]:
    """Resolve output paths, splitting spin-polarized dat files."""

    if args.format != "dat":
        path = None if args.output in (None, "-") else Path(args.output).resolve()
        return [(None, None, path)]

    if args.output is None:
        base = f"{prefix}.arestools.{kind}"
        if spins:
            return [
                (
                    spin,
                    _spin_label(spin),
                    Path(f"{base}.{_spin_label(spin)}.dat").resolve(),
                )
                for spin in spins
            ]
        return [(None, None, Path(f"{base}.dat").resolve())]

    if args.output == "-":
        if len(spins) > 1:
            raise UsageError("multiple spin .dat outputs require a file base path")
        if spins:
            spin = spins[0]
            return [(spin, _spin_label(spin), None)]
        return [(None, None, None)]

    path = Path(args.output)
    if not spins:
        return [(None, None, path.resolve())]
    targets: list[tuple[int | None, str | None, Path | None]] = []
    for spin in spins:
        label = _spin_label(spin)
        if path.suffix:
            target = path.with_name(f"{path.stem}.{label}{path.suffix}")
        else:
            target = path.with_name(f"{path.name}.{label}")
        targets.append((spin, label, target.resolve()))
    return targets


def _handle_bands_extract(args: argparse.Namespace) -> int:
    if args.energy_window is not None and args.energy_unit is None:
        raise UsageError("--energy-window requires --energy-unit ha|ev")
    if args.energy_unit is not None and args.energy_window is None:
        raise UsageError("--energy-unit requires --energy-window")
    if args.relative_to_fermi and not args.wide:
        raise UsageError("--relative-to-fermi requires --wide")

    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("bands", "eigen"),
    )
    data_path = source.artifact

    data = read_bands(data_path)
    source_spins = sorted({row.spin for row in data.rows})
    spin = {"all": None, "up": 1, "down": 2}[args.spin]
    band_min: int | None = None
    band_max: int | None = None
    if args.band_range is not None:
        band_min, band_max = args.band_range
    energy_min: float | None = None
    energy_max: float | None = None
    energy_unit: str | None = None
    if args.energy_window is not None:
        energy_min, energy_max = args.energy_window
        energy_unit = args.energy_unit

    data = filter_bands(
        data,
        spin=spin,
        band_min=band_min,
        band_max=band_max,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=energy_unit,
    )
    fermi_ev = (
        source.fermi_energy_ha * HARTREE_TO_EV if source.fermi_energy_ha is not None else None
    )
    selected_spins = sorted({row.spin for row in data.rows})
    targets = _extract_output_targets(
        args,
        source.prefix,
        "band",
        selected_spins if len(source_spins) > 1 else [],
    )
    for target_spin, _label, output_path in targets:
        if output_path is not None and output_path == data_path:
            raise FileIOError(
                "refusing to overwrite the selected input artifact",
                hint="choose a different --output path",
            )
        target_data = filter_bands(data, spin=target_spin) if target_spin is not None else data
        if args.wide:
            text = render_dataset(
                to_wide_bands(
                    target_data,
                    relative_to_fermi=args.relative_to_fermi,
                    fermi_energy_ev=fermi_ev,
                ),
                args.format,
                include_metadata=args.format in {"json", "dat"},
            )
        else:
            text = render_dataset(
                to_dataset(target_data),
                args.format,
                include_metadata=True,
            )
        if output_path is None:
            sys.stdout.write(text)
        else:
            write_text(output_path, text, force=args.force)
    return 0


def _handle_dos_extract(args: argparse.Namespace) -> int:
    if args.relative_to_fermi and not args.wide:
        raise UsageError("--relative-to-fermi requires --wide")
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("dos",) if args.kind == "total" else ("pdos",),
    )
    data_path = source.artifact

    data = read_dos_total(data_path) if args.kind == "total" else read_dos_projected(data_path)
    fermi_ev = (
        source.fermi_energy_ha * HARTREE_TO_EV if source.fermi_energy_ha is not None else None
    )
    if args.format == "dat":
        to_dataset_dos(data, spin=args.spin)
    if data.nspin == 2 and (
        args.kind == "total" or all(channel.s_z is not None for channel in data.channels)
    ):
        if args.spin == "all":
            target_spins = [1, 2]
        else:
            target_spins = [1 if args.spin == "up" else 2]
    else:
        target_spins = []
    targets = _extract_output_targets(
        args,
        source.prefix,
        "dos" if args.kind == "total" else "pdos",
        target_spins,
    )
    for target_spin, _label, output_path in targets:
        if output_path is not None and output_path == data_path:
            raise FileIOError(
                "refusing to overwrite the selected input artifact",
                hint="choose a different --output path",
            )
        if args.format == "dat":
            spin_arg = "all" if target_spin is None else ("up" if target_spin == 1 else "down")
        else:
            spin_arg = args.spin
        if args.wide:
            text = render_dataset(
                to_wide_dos(
                    data,
                    spin=spin_arg,
                    relative_to_fermi=args.relative_to_fermi,
                    fermi_energy_ev=fermi_ev,
                ),
                args.format,
                include_metadata=args.format in {"json", "dat"},
            )
        else:
            text = render_dataset(
                to_dataset_dos(data, spin=spin_arg),
                args.format,
                include_metadata=True,
            )
        if output_path is None:
            sys.stdout.write(text)
        else:
            write_text(output_path, text, force=args.force)
    return 0


def _handle_bands_plot(args: argparse.Namespace) -> int:
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("bands", "eigen"),
    )
    data_path = source.artifact
    output_path, _ = resolve_image_path(args.output, "bands.png")
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    data = read_bands(data_path)
    plot_bands(
        data,
        output_path,
        show=args.show,
        force=args.force,
        energy_min=args.energy_window[0] if args.energy_window else None,
        energy_max=args.energy_window[1] if args.energy_window else None,
        fermi_energy_ha=source.fermi_energy_ha,
    )
    return 0


def _handle_dos_plot(args: argparse.Namespace) -> int:
    if args.energy_window is not None and args.energy_unit is None:
        raise UsageError("--energy-window requires --energy-unit ha|ev")
    if args.energy_unit is not None and args.energy_window is None:
        raise UsageError("--energy-unit requires --energy-window")
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("dos",) if args.kind == "total" else ("pdos",),
    )
    data_path = source.artifact
    output_path, _ = resolve_image_path(args.output, "dos.png")
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    data = read_dos_total(data_path) if args.kind == "total" else read_dos_projected(data_path)
    energy_min: float | None = None
    energy_max: float | None = None
    energy_unit: str | None = None
    if args.energy_window is not None:
        energy_min, energy_max = args.energy_window
        energy_unit = args.energy_unit
    plot_dos(
        data,
        output_path,
        show=args.show,
        force=args.force,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=energy_unit,
    )
    return 0


def _handle_optics_extract(args: argparse.Namespace) -> int:
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("optics",),
    )
    data_path = source.artifact
    output_path = None if args.output in (None, "-") else Path(args.output).resolve()
    if output_path is not None and output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    data = read_optics(data_path)
    text = render_dataset(optics_to_dataset(data), args.format)
    if output_path is None:
        sys.stdout.write(text)
    else:
        write_text(output_path, text, force=args.force)
    return 0


def _handle_optics_plot(args: argparse.Namespace) -> int:
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=("optics",),
    )
    data_path = source.artifact
    output_path, _ = resolve_image_path(args.output, "optics.png")
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    plot_optics(
        read_optics(data_path),
        output_path,
        show=args.show,
        force=args.force,
        component=args.component,
        part=args.part,
    )
    return 0


def _handle_pao_extract(args: argparse.Namespace) -> int:
    if args.file is None and args.kind is None:
        raise UsageError("--kind is required when --dir is used without --file")
    kinds = (
        (PAO_KIND_ARTIFACTS[args.kind],)
        if args.kind is not None
        else tuple(PAO_KIND_ARTIFACTS.values())
    )
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=kinds,
    )
    data_path = source.artifact
    output_path = None if args.output in (None, "-") else Path(args.output).resolve()
    if output_path is not None and output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    text = render_dataset(read_pao_dataset(data_path), args.format)
    if output_path is None:
        sys.stdout.write(text)
    else:
        write_text(output_path, text, force=args.force)
    return 0


def _handle_pao_plot(args: argparse.Namespace) -> int:
    if args.file is None and args.kind is None:
        raise UsageError("--kind is required when --dir is used without --file")
    kinds = (
        (PAO_KIND_ARTIFACTS[args.kind],)
        if args.kind is not None
        else tuple(PAO_KIND_ARTIFACTS.values())
    )
    source = resolve_data_source(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
        file=args.file,
        kinds=kinds,
    )
    data_path = source.artifact
    kind = args.kind if args.kind is not None else detect_pao_kind(data_path)
    if kind not in PAO_PLOT_KINDS:
        raise InputError(
            f"cannot plot PAO result kind {kind!r}",
            hint="supported plot kinds: " + ", ".join(PAO_PLOT_KINDS),
        )
    default_name = f"pao_{kind.replace('-', '_')}.png"
    output_path, _ = resolve_image_path(args.output, default_name)
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    if kind in {"bands", "bands-eigen"}:
        plot_bands(
            read_bands(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind == "dos":
        plot_dos(
            read_dos_total(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    else:
        plot_optics(
            read_pao_eps(data_path),
            output_path,
            show=args.show,
            force=args.force,
            component=args.component,
            part=args.part,
        )
    return 0


def _epc_kinds(args: argparse.Namespace) -> tuple[str, ...]:
    if args.file is None and args.kind is None:
        raise UsageError("--kind is required when --dir is used without --file")
    if args.kind is None:
        return tuple(EPC_KIND_ARTIFACTS.values())
    return (EPC_KIND_ARTIFACTS[args.kind],)


def _handle_epc_extract(args: argparse.Namespace) -> int:
    source = resolve_data_source(
        args.dir,
        file=args.file,
        kinds=_epc_kinds(args),
        fixed_files=EPC_FIXED_FILES,
    )
    data_path = source.artifact
    output_path = None if args.output in (None, "-") else Path(args.output).resolve()
    if output_path is not None and output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    text = render_dataset(read_epc_dataset(data_path), args.format)
    if output_path is None:
        sys.stdout.write(text)
    else:
        write_text(output_path, text, force=args.force)
    return 0


def _handle_epc_plot(args: argparse.Namespace) -> int:
    source = resolve_data_source(
        args.dir,
        file=args.file,
        kinds=_epc_kinds(args),
        fixed_files=EPC_FIXED_FILES,
    )
    data_path = source.artifact
    kind = args.kind if args.kind is not None else detect_epc_kind(data_path)
    if kind not in EPC_PLOT_KINDS:
        raise InputError(
            f"cannot plot EPC result kind {kind!r}",
            hint="supported plot kinds: " + ", ".join(EPC_PLOT_KINDS),
        )
    default_name = f"epc_{kind.replace('-', '_')}.png"
    output_path, _ = resolve_image_path(args.output, default_name)
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    if kind == "phonon-spectrum":
        plot_phonon_spectrum(
            read_phonon_spectrum(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind == "phonon-dos":
        plot_phonon_dos(
            read_phonon_dos(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind == "phonon-thermal":
        plot_phonon_thermal(
            read_phonon_thermal(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    else:
        plot_alpha2f(
            read_alpha2f(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    return 0


def _handle_epc_input(args: argparse.Namespace) -> int:
    extra: dict[str, str] = {}
    for item in args.epc_set:
        if "=" not in item:
            raise UsageError(
                f"--set expects KEY=VALUE, got {item!r}",
                hint="for example --set calcElphLambda=true",
            )
        key, value = item.split("=", 1)
        extra[key] = value
    output = (
        Path(args.output) if args.output is not None else Path(default_epc_output(args.calc_type))
    )
    if args.output == "-":
        raise UsageError(
            "--output must be a file path",
            hint="omit --output or pass a configuration filename",
        )
    input_file = build_epc_input(
        source=args.source,
        output=output,
        calc_type=args.calc_type,
        calc_method=args.calc_method,
        calc_run=args.calc_run,
        q_mesh=args.qmesh,
        k_mesh=args.kmesh,
        super_matrix=args.supermatrix,
        extra=extra,
    )
    if args.dry_run:
        if output.exists() and not args.force:
            raise FileIOError(
                f"output file already exists: {output}",
                hint="choose a different path or pass --force to replace it",
            )
        return 0
    write_text(output, input_file.render(), force=args.force)
    return 0


_DIRECT_KPOINT_OPTIONS = (
    "grid",
    "spacing",
    "generators",
    "points",
    "shift",
    "path",
    "path_file",
    "npoints",
    "auto_path",
    "pbc",
)


def _has_direct_kpoint_options(args: argparse.Namespace) -> bool:
    return any(getattr(args, name) not in (None, False) for name in _DIRECT_KPOINT_OPTIONS)


def _print_notes(notes: Sequence[str]) -> None:
    for note in notes:
        print(f"arestools: note: {note}", file=sys.stderr)


def _build_kpoints_from_args(
    args: argparse.Namespace,
    *,
    mode: str,
    structure_path: str | Path | None = None,
) -> tuple[dict[str, Any], list[Path], list[str]]:
    options: dict[str, object] = {
        "grid": args.grid,
        "shift": args.shift,
        "spacing": args.spacing,
        "generators": args.generators,
        "points": args.points,
        "npoints": args.npoints,
        "path": args.path,
    }
    source_paths: list[Path] = []
    notes: list[str] = []
    pbc = list(args.pbc) if args.pbc is not None else [1, 1, 1]
    if args.auto_path:
        if mode != "line":
            raise InputError("--auto-path is only valid with --kpoints line")
        if args.path is not None or args.path_file is not None:
            raise InputError("--auto-path cannot be combined with --path or --path-file")
        selected_structure = (
            structure_path if structure_path is not None else getattr(args, "structure", None)
        )
        if selected_structure is None:
            raise InputError("--auto-path requires --structure")
        if args.npoints is None:
            raise InputError("line mode requires --npoints")
        structure = read_structure(selected_structure)
        nodes, auto_notes = ase_auto_path(structure, pbc=pbc)
        options["path"] = nodes
        source_paths.append(Path(selected_structure).resolve())
        notes.extend(auto_notes)
    else:
        if structure_path is None and getattr(args, "structure", None) is not None:
            raise InputError("--structure is only valid with --auto-path")
        if pbc != [1, 1, 1]:
            raise InputError("--pbc is only valid with --auto-path")
        if args.path_file is not None:
            if mode != "line":
                raise InputError("--path-file is only valid for line mode")
            if args.path is not None:
                raise InputError("use either --path or --path-file, not both")
            options["path"] = read_manual_path(args.path_file)
            source_paths.append(Path(args.path_file).resolve())
        elif mode == "line" and args.path is not None:
            options["path"] = parse_manual_path(args.path)
    if mode == "explicit" and args.points is not None:
        options["points"] = read_explicit_points(args.points)
        source_paths.append(Path(args.points).resolve())
    if mode == "reduced" and args.generators is not None:
        options["generators"] = parse_generators(args.generators)
    return build_fragment(mode, **options), source_paths, notes


def _handle_structure(args: argparse.Namespace) -> int:
    structure = read_structure(args.input)
    if args.structure_command == "supercell":
        result = supercell(structure, args.repeat)
    elif args.structure_command == "fix":
        selection = parse_atom_selection(args.atoms, structure.natoms)
        parse_axes(args.axes)
        result = fix_atoms(structure, selection, args.axes)
    elif args.structure_command == "vacuum":
        result = vacuum(structure, args.thickness, axis={"a": 0, "b": 1, "c": 2}[args.axis])
    elif args.structure_command == "align-z":
        result = align_z(structure)
    else:  # pragma: no cover - argparse restricts the subcommand
        raise UsageError(f"unknown structure action {args.structure_command!r}")
    write_structure(result, args.output, force=args.force)
    return 0


def _handle_config_init(args: argparse.Namespace) -> int:
    structure_path = resolve_init_structure(
        structure_path=args.structure,
        outdir=args.outdir,
        prefix=args.prefix,
    )
    outdir = args.outdir or "out"
    direct_mode = args.kpoints if args.kpoints in KPOINT_MODES else None
    kpoints_path: str | None = None
    kpoints_fragment: dict[str, Any] | None = None
    source_paths: list[Path] = []
    notes: list[str] = []
    if direct_mode is not None:
        kpoints_fragment, source_paths, notes = _build_kpoints_from_args(
            args,
            mode=direct_mode,
            structure_path=structure_path,
        )
    else:
        if _has_direct_kpoint_options(args):
            raise InputError(
                f"direct k-point options require --kpoints MODE, got {args.kpoints!r}",
                hint="pass --kpoints gamma|automatic|spacing|reduced|explicit|line",
            )
        kpoints_path = args.kpoints
    output_path = args.output if args.output is not None else f"{args.task}.toml"
    write_init_config(
        output_path=output_path,
        force=args.force,
        task=args.task,
        structure_path=structure_path,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=source_paths,
        species=args.species,
        pseudo_dir=args.pseudo_dir,
        nspin=args.nspin,
        lspinorb=args.lspinorb,
        starting_magnetization=args.starting_magnetization,
        spin_angle=args.spin_angle,
        input_dft=args.input_dft,
        xc_backend=args.xc_backend,
        vdw_correction=args.vdw_correction,
        hubbard=args.hubbard,
        hubbard_atom=args.hubbard_atom,
        dftu_formulation=args.dftu_formulation,
        dftu_projector=args.dftu_projector,
        v_pairs=args.v_pairs,
        prefix=args.prefix,
        outdir=outdir,
        ecut=args.ecut,
        erho=args.erho,
        fft_grid=args.fft_grid,
        cell_dofree=args.cell_dofree,
    )
    _print_notes(notes)
    if args.task == "md":
        print(
            "arestools: warning: current ARES rejects the md task; "
            "the generated template is not runnable.",
            file=sys.stderr,
        )
    return 0


def _format_config_check(report: ConfigCheckReport) -> str:
    if not report.errors and not report.warnings:
        return f"OK: {report.file}"
    lines: list[str] = []
    for label, issues in (("ERROR", report.errors), ("WARNING", report.warnings)):
        for issue in issues:
            lines.append(f"{label} [{issue.code}] {issue.path}: {issue.message}")
            if issue.hint:
                lines.append(f"  hint: {issue.hint}")
    lines.append(f"error(s): {len(report.errors)}, warning(s): {len(report.warnings)}")
    return "\n".join(lines)


def _handle_config_check(args: argparse.Namespace) -> int:
    report = check_config(args.file)
    if args.json:
        print(json.dumps(report.as_dict(), indent=2, ensure_ascii=False))
    else:
        print(_format_config_check(report))
    return 0 if report.ok else EXIT_INPUT


def _handle_config_apply(args: argparse.Namespace) -> int:
    result = apply_fragment(
        args.target,
        args.fragment,
        replace=args.replace,
        dry_run=args.dry_run,
    )
    for warning in result.warnings:
        print(f"arestools: warning: {warning}", file=sys.stderr)
    if args.dry_run:
        if result.diff:
            sys.stdout.write(result.diff)
            if not result.diff.endswith("\n"):
                sys.stdout.write("\n")
    elif result.changed:
        print(f"applied: {result.target}")
        print(f"backup: {result.backup}")
    else:
        print(f"no changes: {result.target}")
    return 0


def _handle_pao_model(args: argparse.Namespace) -> int:
    _path, notices = derive_config(
        source_path=args.source,
        task="pao",
        output_path=args.output,
        nbnd=args.nbnd,
        pao_options=_pao_model_options(args) or None,
        pao_intent=args.pao_intent,
        force=args.force,
        dry_run=args.dry_run,
    )
    for notice in notices:
        print(f"arestools: warning: {notice}", file=sys.stderr)
    return 0


def _handle_pao_properties(args: argparse.Namespace) -> int:
    _path, notices = generate_pao_config(
        source_path=args.source,
        output_path=args.output,
        overrides=_pao_property_overrides(args) or None,
        force=args.force,
        dry_run=args.dry_run,
    )
    for notice in notices:
        print(f"arestools: warning: {notice}", file=sys.stderr)
    return 0


def _handle_nscf(args: argparse.Namespace) -> int:
    raw_kpoints = args.kpoints_path
    direct_mode = raw_kpoints if raw_kpoints in KPOINT_MODES else None
    kpoints_path: str | None = None
    kpoints_fragment: dict[str, Any] | None = None
    source_paths: list[Path] = []
    notes: list[str] = []
    if direct_mode is not None:
        structure_path = None
        if args.auto_path:
            structure_path = source_structure_path(args.source)
            if structure_path is None:
                raise InputError(
                    "--auto-path requires the SCF source to reference a structure file",
                    hint="add a structure path to the source, or use --path/--path-file",
                )
        kpoints_fragment, source_paths, notes = _build_kpoints_from_args(
            args,
            mode=direct_mode,
            structure_path=structure_path,
        )
    else:
        if _has_direct_kpoint_options(args):
            raise InputError(
                f"direct k-point options require --kpoints MODE, got {raw_kpoints!r}",
                hint="pass --kpoints line|explicit with its options or a fragment FILE",
            )
        kpoints_path = raw_kpoints
    _path, notices = derive_config(
        source_path=args.source,
        task=args.task,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=source_paths,
        nbnd=args.nbnd,
        optics_path=args.optics_path,
        optics_omega_max=args.optics_omega_max,
        optics_npoints=args.optics_npoints,
        optics_broadening=args.optics_broadening,
        pao_options=_pao_model_options(args) or None,
        attach_pao=args.attach_pao,
        output_path=args.output,
        force=args.force,
        dry_run=args.dry_run,
    )
    _print_notes(notes)
    for notice in notices:
        print(f"arestools: warning: {notice}", file=sys.stderr)
    return 0


def _handle_kpoints_generate(args: argparse.Namespace) -> int:
    source_path: Path | None = None
    notes: list[str] = []
    options: dict[str, object] = {
        "grid": args.grid,
        "shift": args.shift,
        "spacing": args.spacing,
        "generators": args.generators,
        "points": args.points,
        "npoints": args.npoints,
        "path": args.path,
    }
    if args.auto_path:
        if args.mode != "line":
            raise InputError("--auto-path is only valid with --mode line")
        if args.path is not None or args.path_file is not None:
            raise InputError("--auto-path cannot be combined with --path or --path-file")
        if args.structure is None:
            raise InputError("--auto-path requires --structure")
        if args.npoints is None:
            raise InputError("line mode requires --npoints")
        structure = read_structure(args.structure)
        nodes, auto_notes = ase_auto_path(structure, pbc=args.pbc)
        options["path"] = nodes
        source_path = Path(args.structure).resolve()
        notes.extend(auto_notes)
    else:
        if args.structure is not None:
            raise InputError("--structure is only valid with --auto-path")
        if args.pbc != [1, 1, 1]:
            raise InputError("--pbc is only valid with --auto-path")
        if args.path_file is not None:
            if args.mode != "line":
                raise InputError("--path-file is only valid for line mode")
            if args.path is not None:
                raise InputError("use either --path or --path-file, not both")
            options["path"] = read_manual_path(args.path_file)
            source_path = Path(args.path_file).resolve()
        elif args.mode == "line" and args.path is not None:
            options["path"] = parse_manual_path(args.path)
    if args.mode == "explicit" and args.points is not None:
        options["points"] = read_explicit_points(args.points)
        source_path = Path(args.points).resolve()
    if args.mode == "reduced" and args.generators is not None:
        options["generators"] = parse_generators(args.generators)
    fragment = build_fragment(args.mode, **options)
    text = render_fragment(fragment)
    _print_notes(notes)
    if args.output == "-":
        sys.stdout.write(text)
        return 0
    output_path = Path(args.output).resolve()
    if source_path is not None and output_path == source_path:
        raise FileIOError(
            "output path must not overwrite the k-point input file",
            hint="choose a different --output path",
        )
    write_text(output_path, text, force=args.force)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arestools",
        description="ARES input/output and configuration tools",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=_version_text(),
        help="show the package version and supported ARES report schema",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    _register_subcommands(subparsers)
    return parser


def _is_interactive() -> bool:
    return bool(sys.stdin.isatty() and sys.stdout.isatty())


def _fail(error: AresToolsError) -> int:
    print(f"arestools: {error}", file=sys.stderr)
    return error.exit_code


def _run_menu() -> int:
    if not _is_interactive():
        raise UsageError(
            "the interactive menu requires an interactive terminal",
            hint="run arestools from a terminal or use a subcommand",
        )
    return menu.run(execute=main, preflight=main)


def _dispatch(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        print(
            "arestools: no command handler is available; use --help to see available commands.",
            file=sys.stderr,
        )
        return EXIT_USAGE
    return int(handler(args))


def main(argv: Sequence[str] | None = None) -> int:
    """``arestools`` 命令行入口。"""
    parser = build_parser()
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        if _is_interactive():
            try:
                return _run_menu()
            except AresToolsError as error:
                return _fail(error)
        parser.print_help()
        print(
            "arestools: a subcommand is required in non-interactive mode; "
            "use --help or a subcommand.",
            file=sys.stderr,
        )
        return EXIT_USAGE
    try:
        args = parser.parse_args(args_list)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else EXIT_USAGE
    try:
        return _dispatch(args, parser)
    except AresToolsError as error:
        return _fail(error)
