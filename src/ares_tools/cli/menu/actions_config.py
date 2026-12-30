"""Configuration input/check/apply menu actions."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from ares_tools.ares import vocabulary
from ares_tools.ares.config import (
    INIT_CELL_DOFREE,
    INIT_DFTU_FORMULATIONS,
    INIT_DFTU_PROJECTORS,
    INIT_TASKS,
    INIT_VDW_RECIPES,
    INIT_XC_BACKENDS,
)
from ares_tools.ares.kpoints import KPOINT_MODES

from .engine import (
    MenuContext,
    MenuItem,
    MenuNode,
    _ask_choice,
    _ask_clearable,
    _ask_list,
    _ask_text,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _MenuBack,
    _MenuQuit,
    _run_form,
    _run_node,
)
from .formatting import _ACTIVE_TOUCHED, _COLOR_ERROR, _COLOR_SUCCESS, _color_line, _summary_line
from .state import ConfigInitDraft, KPointDraft
from .validators import (
    _float_triplet,
    _int_triplet,
    _nonnegative_float,
    _positive_float,
    _positive_int,
    _validate_atom_hubbard_entry,
    _validate_file,
    _validate_generators,
    _validate_hubbard_entry,
    _validate_magnetization_entry,
    _validate_manual_path,
    _validate_nspin,
    _validate_species_entry,
    _validate_spin_angle_entry,
)


def _action_config_check(ctx: MenuContext) -> None:
    draft = ctx.config_check

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_text("Configuration file (ARES TOML)", default=draft.config)

    def edit_json(_: MenuContext) -> None:
        draft.json_output = _ask_yes_no(
            "JSON output (machine-readable)?", default=draft.json_output
        )

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Configuration file (ARES TOML)", edit_config),
            _FormField("JSON output (machine-readable)", edit_json),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label="Check configuration",
    )


def _action_config_apply(ctx: MenuContext) -> None:
    draft = ctx.config_apply

    def edit_target(_: MenuContext) -> None:
        draft.target = _ask_text("Target config (ARES TOML)", default=draft.target)

    def edit_fragment(_: MenuContext) -> None:
        draft.fragment = _ask_clearable(
            "Fragment file (TOML with one top-level section)", draft.fragment
        )

    def edit_replace(_: MenuContext) -> None:
        draft.replace = _ask_yes_no("Replace existing section if present?", default=draft.replace)

    def edit_dry_run(_: MenuContext) -> None:
        draft.dry_run = _ask_yes_no("Dry run (show changes only)?", default=draft.dry_run)

    def execute() -> None:
        if not draft.fragment:
            ctx.screen.error(
                "Fragment file is not set.",
                hint="choose option 2 (Fragment file).",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Target config (ARES TOML)", edit_target),
            _FormField(
                "Fragment file (TOML with one top-level section)",
                edit_fragment,
                required=lambda: not draft.fragment,
            ),
            _FormField("Replace existing section", edit_replace),
            _FormField("Dry run (show changes only)", edit_dry_run),
        ),
        execute=execute,
        run_label="Apply fragment",
    )


def _edit_config_task(ctx: MenuContext) -> None:
    ctx.config_init.task = _ask_choice(
        "Task\n"
        "  scf: single-point SCF; relax: atomic positions\n"
        "  vc-relax: cell and atoms; md: molecular dynamics",
        INIT_TASKS,
        default=ctx.config_init.task,
    )


def _edit_config_structure(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.structure = _ask_clearable(
        "Structure file (ares.cell; optional)", draft.structure, _validate_file
    )
    draft.outdir = _ask_clearable("Outdir (ARES output directory; optional)", draft.outdir)


def _edit_kpoints(
    draft: KPointDraft,
    *,
    modes: Sequence[str] = KPOINT_MODES,
    prompt: str | None = None,
) -> None:
    mode_prompt = prompt or (
        "K-point mode\n"
        "  gamma: Gamma only; automatic: regular NX NY NZ grid\n"
        "  spacing: reciprocal-space spacing; reduced: ARES KGEN/KSHIFT\n"
        "  explicit: weighted points file; line: band path"
    )
    mode = _ask_choice(mode_prompt, modes)
    draft.reset(mode)
    if mode == "automatic":
        draft.grid = _ask_text(
            "Grid (NX NY NZ; k-point mesh, e.g. 4 4 4)",
            default="4 4 4",
            validator=_int_triplet("Grid", minimum=1),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ; 0 or 1 per direction, e.g. 0 0 0)",
            allow_empty=True,
            validator=_int_triplet("Shift", minimum=0, maximum=1),
        )
    elif mode == "spacing":
        draft.spacing = _ask_text(
            "Spacing\n  reciprocal-space spacing in 1/Angstrom; e.g. 0.2",
            default="0.2",
            validator=_positive_float("Spacing"),
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ; 0 or 1 per direction, e.g. 0 0 0)",
            allow_empty=True,
            validator=_int_triplet("Shift", minimum=0, maximum=1),
        )
    elif mode == "reduced":
        draft.generators = _ask_text(
            "Generators (a;b;c rows, semicolon-separated)\n"
            "  example: 0,0,0.125;0.125,0,0.125;0.125,0.125,0",
            validator=_validate_generators,
        )
        draft.shift = _ask_text(
            "Shift (SX SY SZ; offsets relative to generator rows, e.g. 0.25 0 0)",
            allow_empty=True,
            validator=_float_triplet("Shift"),
        )
    elif mode == "explicit":
        draft.points = _ask_text(
            "Points file (each line: fractional kx ky kz weight)",
            validator=_validate_file,
        )
    elif mode == "line":
        source = _ask_choice(
            "Path source\n"
            "  auto: ASE default high-symmetry path\n"
            "  text: enter labeled nodes here\n"
            "  file: read nodes from a file",
            ("auto", "text", "file"),
            default="text",
        )
        if source == "text":
            draft.path = _ask_text(
                "Path text (e.g. G:0,0,0;X:0.5,0,0;M:0.5,0.5,0)",
                validator=_validate_manual_path,
            )
        elif source == "file":
            draft.path_file = _ask_text(
                "Path file (one node per line, e.g. X:0.5,0,0)",
                validator=_validate_file,
            )
        else:
            draft.auto_path = True
            draft.pbc = _ask_text(
                "PBC (periodic boundary conditions; PX PY PZ)\n"
                "  1=periodic, 0=isolated; at least one direction must be 1\n"
                "  examples:\n"
                "    3D: 1 1 1\n"
                "    2D sheet: 1 1 0\n"
                "    1D chain: 1 0 0\n"
                "  Enter PX PY PZ",
                default="1 1 1",
                validator=_int_triplet("PBC", minimum=0, maximum=1),
            )
        draft.npoints = _ask_text(
            "Points per segment (k points between path nodes)",
            default="20",
            validator=_positive_int("npoints"),
        )


def _edit_config_kpoints(ctx: MenuContext) -> None:
    _edit_kpoints(ctx.config_init.kpoints)


def _edit_config_advanced_spin(ctx: MenuContext) -> None:
    draft = ctx.config_init
    nspin = _ask_clearable(
        "NSPIN\n  1=non-spin, 2=collinear spin, 4=noncollinear/SOC",
        draft.nspin,
        _validate_nspin,
    )
    draft.nspin = nspin
    draft.lspinorb = _ask_yes_no("Enable LSPINORB (spin-orbit coupling)?", default=draft.lspinorb)
    draft.starting_magnetization = _ask_list(
        "Starting magnetization entries\n  LABEL:VALUE; e.g. Si:1.0",
        draft.starting_magnetization,
        _validate_magnetization_entry,
    )
    draft.spin_angle = _ask_list(
        "Spin angle entries\n  LABEL:THETA:PHI; e.g. Si:0.0:0.0",
        draft.spin_angle,
        _validate_spin_angle_entry,
    )


def _edit_config_advanced_xc(ctx: MenuContext) -> None:
    draft = ctx.config_init
    chosen = _ask_choice(
        "Functional / hybrid functional (INPUT_DFT)",
        ("default", *vocabulary.INPUT_DFT_NAMES),
        default=draft.input_dft,
        allow_empty=True,
    )
    draft.input_dft = None if chosen in {"", "default"} else chosen
    draft.xc_backend = (
        _ask_choice(
            "XC backend (builtin or libxc)",
            INIT_XC_BACKENDS,
            default=draft.xc_backend,
            allow_empty=True,
        )
        or None
    )


def _edit_config_advanced_vdw(ctx: MenuContext) -> None:
    draft = ctx.config_init
    current = draft.vdw_correction or "none"
    draft.vdw_correction = _ask_choice(
        "vdW correction (none/d3/d3m)",
        INIT_VDW_RECIPES,
        default=current,
    )
    if draft.vdw_correction == "none":
        draft.vdw_correction = None


def _edit_config_advanced_dftu(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.hubbard = _ask_list(
        "Hubbard entries\n  TARGET:ORBITAL:U[:J]; e.g. Si:3d:4.0",
        draft.hubbard,
        _validate_hubbard_entry,
    )
    draft.hubbard_atom = _ask_list(
        "Hubbard atom entries\n  ATOM:ORBITAL:U[:J]; e.g. 1:3d:4.0",
        draft.hubbard_atom,
        _validate_atom_hubbard_entry,
    )
    draft.dftu_formulation = (
        _ask_choice(
            "DFT+U formulation (U correction form)",
            INIT_DFTU_FORMULATIONS,
            default=draft.dftu_formulation,
            allow_empty=True,
        )
        or None
    )
    draft.dftu_projector = (
        _ask_choice(
            "DFT+U projector (projector type)",
            INIT_DFTU_PROJECTORS,
            default=draft.dftu_projector,
            allow_empty=True,
        )
        or None
    )
    draft.v_pairs = _ask_clearable("V-pairs file (optional)", draft.v_pairs, _validate_file)


def _edit_config_advanced_cutoff(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.ecut = _ask_clearable(
        "ECUT (plane-wave cutoff in Ha; e.g. 50)", draft.ecut, _nonnegative_float("ECUT")
    )
    draft.erho = _ask_clearable(
        "ERHO (density cutoff in Ha; e.g. 200)", draft.erho, _nonnegative_float("ERHO")
    )
    draft.fft_grid = _ask_clearable(
        "FFT grid (N1 N2 N3; e.g. 36 36 36)", draft.fft_grid, _int_triplet("FFT grid", minimum=1)
    )


def _edit_config_advanced_species(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.species = _ask_list(
        "Species entries\n  LABEL:PSEUDO; e.g. Si:Si.upf", draft.species, _validate_species_entry
    )
    pseudo_dir = _ask_clearable("Pseudo directory (UPF folder)", draft.pseudo_dir)
    draft.pseudo_dir = pseudo_dir or "."


def _edit_config_advanced_prefix(ctx: MenuContext) -> None:
    draft = ctx.config_init
    draft.prefix = _ask_clearable("Prefix (output file prefix; e.g. Si2O2)", draft.prefix)


def _edit_config_cell_dofree(ctx: MenuContext) -> None:
    draft = ctx.config_init
    if draft.task != "vc-relax":
        ctx.screen.error(
            f"Cell constraints are only used by vc-relax; current task is {draft.task!r}.",
            hint="go back and set option 1 (Task) to vc-relax.",
        )
        return
    draft.cell_dofree = _ask_choice(
        "Cell degrees of freedom",
        INIT_CELL_DOFREE,
        default=draft.cell_dofree,
    )


def _config_init_header_lines(draft: ConfigInitDraft) -> list[str]:
    structure_display = draft.structure or (
        "final cell in outdir (default)" if draft.outdir else "ares.cell (default)"
    )
    outdir_display = draft.outdir or "out (default)"
    kpoints_display = draft.kpoints.summary()
    if draft.kpoints.mode is None:
        kpoints_display = "not set (required)"
    return [
        "SCF/relax input generation",
        "Current settings:",
        _summary_line(f"  Task      = {draft.task}", keys=("task",)),
        _summary_line(f"  Structure = {structure_display}", keys=("structure",)),
        _summary_line(f"  Outdir    = {outdir_display}", keys=("structure",)),
        _summary_line(
            f"  K-points  = {kpoints_display}",
            required=draft.kpoints.mode is None,
            keys=("kpoints",),
        ),
        _summary_line(f"  Advanced  = {draft.advanced_summary()}", keys=("advanced",)),
        _summary_line(f"  Output    = {draft.resolved_output()}", keys=("output",)),
        _summary_line(
            f"  Overwrite = {'yes' if draft.force else 'no'}",
            keys=("overwrite",),
        ),
    ]


def _config_init_lines(draft: ConfigInitDraft, touched: set[str]) -> list[str]:
    def colored(text: str, key: str) -> str:
        return _color_line(text, _COLOR_SUCCESS, sys.stdout) if key in touched else text

    kpoints_line = "3. K-points" + (
        f" ({draft.kpoints.mode})" if draft.kpoints.mode is not None else " (required)"
    )
    if draft.kpoints.mode is None:
        kpoints_line = _color_line(kpoints_line, _COLOR_ERROR, sys.stdout)
    elif "kpoints" in touched:
        kpoints_line = _color_line(kpoints_line, _COLOR_SUCCESS, sys.stdout)
    return [
        colored("1. Task (scf/relax/vc-relax/md)", "task"),
        colored("2. Structure / output directory", "structure"),
        kpoints_line,
        colored("4. Advanced settings (spin, XC, cutoffs, ...)", "advanced"),
        colored("5. Output path", "output"),
        colored(
            f"6. Overwrite output ({'yes' if draft.force else 'no'})",
            "overwrite",
        ),
        "7. Generate input file and exit",
        "0. Back",
        "q. Quit",
    ]


def _action_config_init(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.config_init
    touched = ctx.field_touched.setdefault("SCF/relax input generation", set())
    token = _ACTIVE_TOUCHED.set(touched)
    screen.set_header(lambda: _config_init_header_lines(draft))
    try:
        while True:
            lines = _config_init_lines(draft, touched)
            screen.set_menu_options(
                [
                    (1, "Task"),
                    (2, "Structure / output directory"),
                    (3, "K-points"),
                    (4, "Advanced settings"),
                    (5, "Output path"),
                    (6, "Overwrite output"),
                    (7, "Generate input file and exit"),
                ]
            )
            screen.draw(lines, "Select: ")
            try:
                choice = screen.read()
            except _MenuBack:
                screen.clear_notice()
                return
            screen.clear()
            if choice in {"q", "quit"}:
                screen.clear_notice()
                raise _MenuQuit
            if choice in {"0", "b"}:
                screen.clear_notice()
                return
            screen.clear_notice()
            snapshot = ctx.snapshot_drafts()
            try:
                if choice == "1":
                    _edit_config_task(ctx)
                    touched.add("task")
                elif choice == "2":
                    _edit_config_structure(ctx)
                    touched.add("structure")
                elif choice == "3":
                    _edit_config_kpoints(ctx)
                    touched.add("kpoints")
                elif choice == "4":
                    _run_node(_ADVANCED_INIT_MENU, ctx)
                    touched.add("advanced")
                elif choice == "5":
                    draft.output = _ask_text("Output config", default=draft.resolved_output())
                    touched.add("output")
                elif choice == "6":
                    draft.force = _ask_yes_no("Overwrite existing output?", default=draft.force)
                    touched.add("overwrite")
                elif choice == "7":
                    screen.clear_command()
                    if draft.kpoints.mode is None:
                        screen.error(
                            "K-points are not set.",
                            hint="choose option 3 (K-points).",
                        )
                        continue
                    _execute_and_exit(ctx, draft.to_argv(), confirm=True)
                else:
                    screen.error(f"Invalid selection: {choice!r}")
            except _MenuBack:
                ctx.restore_drafts(snapshot)
                screen.clear_notice()
    finally:
        _ACTIVE_TOUCHED.reset(token)
        screen.clear_notice()
        screen.clear_header()
        screen.clear()


_ADVANCED_INIT_MENU = MenuNode(
    "SCF/relax input generation > Advanced",
    (
        MenuItem("Spin and SOC (magnetism, spin-orbit)", action=_edit_config_advanced_spin),
        MenuItem("XC and hybrid functional", action=_edit_config_advanced_xc),
        MenuItem("vdW correction", action=_edit_config_advanced_vdw),
        MenuItem("DFT+U and V corrections", action=_edit_config_advanced_dftu),
        MenuItem("Cutoff and FFT grid", action=_edit_config_advanced_cutoff),
        MenuItem("Cell constraints (vc-relax only)", action=_edit_config_cell_dofree),
        MenuItem(
            "Species mapping and pseudopotential directory", action=_edit_config_advanced_species
        ),
        MenuItem("Output prefix", action=_edit_config_advanced_prefix),
    ),
)
