"""Argument parser and subcommand registration."""

from __future__ import annotations

import argparse

from ares_tools.ares.config import (
    INIT_CELL_DOFREE,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_NSPIN,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
    NSCF_TASKS,
)
from ares_tools.ares.epc import (
    EPC_CALC_RUNS,
    EPC_CALC_TYPES,
    EPC_METHODS,
)
from ares_tools.ares.kpoints import (
    KPOINT_MODES,
)
from ares_tools.results.epc import (
    EPC_KIND_ARTIFACTS,
    EPC_PLOT_KINDS,
)
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.pao import PAO_ALL_PLOT_KINDS, PAO_KIND_ARTIFACTS

from .commands.inputs import (
    _handle_config_apply,
    _handle_config_check,
    _handle_config_init,
    _handle_epc_input,
    _handle_nscf,
    _handle_pao_model,
    _handle_pao_properties,
)
from .commands.inspect import _handle_inspect
from .commands.kpoints import _handle_kpoints_generate
from .commands.results import (
    _handle_bands_extract,
    _handle_bands_plot,
    _handle_dos_extract,
    _handle_dos_plot,
    _handle_epc_extract,
    _handle_epc_plot,
    _handle_optics_extract,
    _handle_optics_plot,
    _handle_pao_extract,
    _handle_pao_plot,
)
from .commands.structure import _handle_structure
from .options import (
    _add_kpoint_generation_arguments,
    _add_pao_projection_arguments,
    _add_pao_property_arguments,
    _add_pao_uv_arguments,
    add_plot_style_options,
    add_run_location_options,
)


def register_subcommands(subparsers: argparse._SubParsersAction) -> None:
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
        help="extract eigenvalues/bands to CSV, TSV, .dat, or JSON",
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
        "--kind",
        choices=("bands", "eigen"),
        action="append",
        default=None,
        help="result kind (repeatable; default: bands if present, otherwise eigen)",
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
        "--kind",
        choices=("bands", "eigen"),
        action="append",
        default=None,
        help="result kind (repeatable; default: bands if present, otherwise eigen)",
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
    add_plot_style_options(bands_plot_parser)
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
        help="extract total DOS or PDOS to CSV, TSV, .dat, or JSON",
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
        action="append",
        default=None,
        help="DOS kind (repeatable; default: total)",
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
        action="append",
        default=None,
        help="DOS kind (repeatable; default: total)",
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
    add_plot_style_options(dos_plot_parser)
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
        help="extract an ARES optics table to CSV, TSV, .dat, or JSON",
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
        choices=("csv", "tsv", "dat", "json"),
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
        "--yscale",
        choices=("linear", "log", "symlog"),
        default="linear",
        help="y-axis scale for optics panels (default: linear)",
    )
    optics_plot_parser.add_argument(
        "--linthresh",
        type=float,
        default=None,
        metavar="VALUE",
        help="linear half-width for the symlog y scale (default: 0.1)",
    )
    optics_plot_parser.add_argument(
        "--diagonal-only",
        action="store_true",
        help="plot only diagonal xx/yy/zz components when --component all",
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
    add_plot_style_options(optics_plot_parser)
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
        help="extract an EPC result to CSV, TSV, .dat, or JSON",
        description="Extract a text or YAML result written by ARES-EPC.",
    )
    epc_extract_parser.add_argument(
        "--dir",
        default=".",
        metavar="RUN",
        help="EPC result directory (default: current directory)",
    )
    epc_extract_parser.add_argument(
        "--config",
        default=None,
        metavar="FILE",
        help="ARES-EPC control input used to derive available result kinds",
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
        action="append",
        default=None,
        help=(
            "EPC result kind (repeatable; required without --file unless --config enables results)"
        ),
    )
    epc_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "dat", "json"),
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
        "--config",
        default=None,
        metavar="FILE",
        help="ARES-EPC control input used to derive available result kinds",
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
        action="append",
        default=None,
        help=(
            "EPC result kind (repeatable; required without --file unless --config enables results)"
        ),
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
    add_plot_style_options(epc_plot_parser)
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
        help="existing input with a PAO assembly model",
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
    pao_properties_parser.add_argument(
        "--kpoints",
        dest="kpoints_path",
        default=None,
        metavar="FILE_OR_MODE",
        help=("band k-point fragment FILE or line mode (only with pao_bands); modes: line"),
    )
    _add_kpoint_generation_arguments(pao_properties_parser)
    _add_pao_property_arguments(pao_properties_parser)
    pao_properties_parser.set_defaults(handler=_handle_pao_properties)

    pao_extract_parser = pao_subparsers.add_parser(
        "extract",
        help="extract a PAO text result to CSV, TSV, .dat, or JSON",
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
        action="append",
        default=None,
        help=(
            "PAO result kind (repeatable; required for directory lookup unless "
            "the input configuration enables results)"
        ),
    )
    pao_extract_parser.add_argument(
        "--format",
        choices=("csv", "tsv", "dat", "json"),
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
        help="plot a PAO result by kind",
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
        choices=PAO_ALL_PLOT_KINDS,
        action="append",
        default=None,
        help=(
            "PAO result kind (repeatable; cond/linresp are derived from the input "
            "configuration; file-detected or configured kinds may omit --kind)"
        ),
    )
    pao_plot_parser.add_argument(
        "--component",
        choices=("all", *OPTICS_COMPONENTS),
        default="all",
        help="component for eps/sigma results (default: all)",
    )
    pao_plot_parser.add_argument(
        "--part",
        choices=("real", "imag", "both"),
        default="both",
        help="real/imag part for eps/sigma results (default: both)",
    )
    pao_plot_parser.add_argument(
        "--diagonal-only",
        action="store_true",
        help="plot only diagonal xx/yy/zz components when --component all",
    )
    pao_plot_parser.add_argument(
        "--energy-window",
        nargs=2,
        type=float,
        metavar=("MIN", "MAX"),
        default=None,
        help=(
            "inclusive visible energy window in eV for PAO bands/dos; "
            "relative to E_F when available for bands"
        ),
    )
    pao_plot_parser.add_argument(
        "--yscale",
        choices=("linear", "log", "symlog"),
        default="linear",
        help="y-axis scale for eps/sigma optical plots (default: linear)",
    )
    pao_plot_parser.add_argument(
        "--linthresh",
        type=float,
        default=None,
        metavar="VALUE",
        help="linear half-width for the symlog y scale (default: 0.1)",
    )
    pao_plot_parser.add_argument(
        "--column",
        default=None,
        metavar="COLUMN",
        help=(
            "numeric column for grid tables (sigma-dc/hall/nernst/mobility); "
            "default is kind-specific"
        ),
    )
    pao_plot_parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        metavar="K",
        help="slice a (T, mu) grid at this temperature in K",
    )
    pao_plot_parser.add_argument(
        "--mu",
        type=float,
        default=None,
        metavar="MU",
        help="slice a (T, mu) grid at this mu value in the table's mu unit",
    )
    pao_plot_parser.add_argument(
        "--spin",
        type=int,
        choices=(0, 1),
        default=None,
        help="select one ARES spin index for a conductivity-family plot (0/1)",
    )
    pao_plot_parser.add_argument(
        "--label",
        default=None,
        metavar="LABEL",
        help="select one linear-response label from the input-derived set",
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
    add_plot_style_options(pao_plot_parser)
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
