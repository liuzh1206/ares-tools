"""Shared CLI option builders and PAO option metadata."""

from __future__ import annotations

import argparse
from typing import Any

from ares_tools.ares import vocabulary
from ares_tools.ares.config import (
    PAO_ACBN0_RESTART_OPTIONS,
    PAO_BASIS_OPTIONS,
    PAO_SHIFT_OPTIONS,
)
from ares_tools.ares.pao import PAO_JDOS_SMEARTYPES, PAO_PROPERTY_FLAGS


def add_plot_style_options(parser: argparse.ArgumentParser) -> None:
    """Add shared figure style options to a plot subcommand."""

    parser.add_argument(
        "--figsize",
        nargs=2,
        type=float,
        metavar=("WIDTH", "HEIGHT"),
        default=None,
        help="override figure size in inches (default: per-plot size)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        metavar="DPI",
        help="output image resolution in DPI (default: 300)",
    )
    parser.add_argument(
        "--title",
        default=None,
        metavar="TEXT",
        help="optional figure title",
    )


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
        choices=PAO_JDOS_SMEARTYPES,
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
