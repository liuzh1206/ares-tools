"""Structure editing menu actions."""

from __future__ import annotations

import sys
from pathlib import Path

from ares_tools.ares.structures import read_structure
from ares_tools.core.errors import AresToolsError

from .engine import (
    MenuContext,
    _ask_choice,
    _ask_text,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _MenuBack,
    _MenuQuit,
    _run_form,
)
from .formatting import _COLOR_SUCCESS, _color_line, _summary_line
from .state import StructureDraft
from .validators import (
    _atom_selector_validator,
    _int_triplet,
    _positive_float,
    _validate_axes,
    _validate_file,
)


def _ask_structure_output(source: str, default: str) -> str:
    def validate(value: str) -> str:
        if Path(value).resolve() == Path(source).resolve():
            raise ValueError("output structure must differ from the input structure")
        return value

    return _ask_text("Output structure", default=default, validator=validate)


def _ask_structure_force(default: bool = False) -> bool:
    return _ask_yes_no("Overwrite existing output?", default=default)


def _structure_summary_line(draft: StructureDraft) -> str:
    line = f"  Structure = {draft.summary()}"
    if draft.source:
        return _color_line(line, _COLOR_SUCCESS, sys.stdout)
    return line


def _structure_header_lines(draft: StructureDraft) -> list[str]:
    return [
        "Structure editing",
        "Current settings:",
        _structure_summary_line(draft),
    ]


def _structure_menu_lines(draft: StructureDraft) -> list[str]:
    structure_line = "1. Structure file (ares.cell)"
    if draft.source:
        structure_line = _color_line(structure_line, _COLOR_SUCCESS, sys.stdout)
    return [
        structure_line,
        "2. Supercell (repeat the cell)",
        "3. Fix atoms (constrain selected atoms)",
        "4. Add vacuum layer",
        "5. Center atoms along z",
        "0. Back",
        "q. Quit",
    ]


def _edit_structure_file(ctx: MenuContext) -> None:
    draft = ctx.structure
    draft.source = _ask_text(
        "Structure file (ares.cell)",
        default=draft.current_source(),
        validator=_validate_file,
    )


def _action_structure(ctx: MenuContext) -> None:
    screen = ctx.screen
    draft = ctx.structure
    screen.set_header(lambda: _structure_header_lines(draft))
    screen.set_parent_options([(1, "Structure file")])
    try:
        while True:
            screen.set_header(lambda: _structure_header_lines(draft))
            screen.set_menu_options(
                [
                    (1, "Structure file"),
                    (2, "Supercell"),
                    (3, "Fix atoms"),
                    (4, "Add vacuum layer"),
                    (5, "Center atoms along z"),
                ]
            )
            screen.draw(_structure_menu_lines(draft), "Select: ")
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
                    _edit_structure_file(ctx)
                elif choice == "2":
                    _action_structure_supercell(ctx)
                elif choice == "3":
                    _action_structure_fix(ctx)
                elif choice == "4":
                    _action_structure_vacuum(ctx)
                elif choice == "5":
                    _action_structure_align_z(ctx)
                else:
                    screen.error(f"Invalid selection: {choice!r}")
            except _MenuBack:
                ctx.restore_drafts(snapshot)
                screen.clear_notice()
    finally:
        screen.clear_parent_options()
        screen.clear_notice()
        screen.clear_header()
        screen.clear()


def _action_structure_supercell(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.supercell

    def edit_repeat(_: MenuContext) -> None:
        draft.repeat = _ask_text(
            "Supercell repeats (NX NY NZ; e.g. 2 2 1)",
            default=draft.repeat,
            validator=_int_triplet("Supercell repeats", minimum=1),
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 2 (Output structure).",
            )
            return
        argv = [
            "structure",
            "supercell",
            source,
            "-o",
            draft.output,
            "--repeat",
            *draft.repeat.split(),
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Supercell",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Repeat    = {draft.repeat}",
                keys=("Supercell repeats",),
            ),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Supercell repeats (NX NY NZ; e.g. 2 2 1)", edit_repeat),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Run supercell",
    )


def _action_structure_fix(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.fix

    def edit_atoms(_: MenuContext) -> None:
        try:
            structure = read_structure(outer.current_source())
        except AresToolsError as error:
            ctx.screen.error(
                str(error),
                hint="go back and set option 1 (Structure file).",
            )
            return
        draft.atoms = _ask_text(
            "Atoms (1-based; e.g. 1-3,5)",
            default=draft.atoms or None,
            validator=_atom_selector_validator(structure.natoms),
        )

    def edit_axes(_: MenuContext) -> None:
        draft.axes = _ask_text(
            "Axes to fix (x/y/z; e.g. xz)",
            default=draft.axes,
            validator=_validate_axes,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if not draft.atoms:
            ctx.screen.error("Atoms are not set.", hint="choose option 1 (Atoms).")
            return
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 3 (Output structure).",
            )
            return
        argv = [
            "structure",
            "fix",
            source,
            "-o",
            draft.output,
            "--atoms",
            draft.atoms,
            "--axes",
            draft.axes,
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Fix atoms",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Atoms     = {draft.atoms or 'not set (required)'}",
                required=not draft.atoms,
                keys=("Atoms",),
            ),
            _summary_line(f"  Axes      = {draft.axes}", keys=("Axes to fix",)),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Atoms (1-based; e.g. 1-3,5)", edit_atoms, required=lambda: not draft.atoms),
            _FormField("Axes to fix (x/y/z; e.g. xz)", edit_axes),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Fix atoms",
    )


def _action_structure_vacuum(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.vacuum

    def edit_thickness(_: MenuContext) -> None:
        draft.thickness = _ask_text(
            "Vacuum thickness per side (Angstrom; e.g. 15)",
            default=draft.thickness,
            validator=_positive_float("Thickness"),
        )

    def edit_axis(_: MenuContext) -> None:
        draft.axis = _ask_choice(
            "Vacuum axis (a/b/c lattice vector; c is usually vacuum)",
            ("a", "b", "c"),
            default=draft.axis,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 3 (Output structure).",
            )
            return
        argv = [
            "structure",
            "vacuum",
            source,
            "-o",
            draft.output,
            "--thickness",
            draft.thickness,
            "--axis",
            draft.axis,
        ]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Vacuum layer",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Thickness = {draft.thickness}",
                keys=("Vacuum thickness",),
            ),
            _summary_line(f"  Axis      = {draft.axis}", keys=("Vacuum axis",)),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Vacuum thickness per side (Angstrom; e.g. 15)", edit_thickness),
            _FormField("Vacuum axis (a/b/c lattice vector; c is usually vacuum)", edit_axis),
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Run vacuum layer",
    )


def _action_structure_align_z(ctx: MenuContext) -> None:
    outer = ctx.structure
    draft = outer.center

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_structure_output(outer.current_source(), draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_structure_force(draft.force)

    def execute() -> None:
        source = outer.current_source()
        if Path(draft.output).resolve() == Path(source).resolve():
            ctx.screen.error(
                "Output structure must differ from the input structure.",
                hint="choose option 1 (Output structure).",
            )
            return
        argv = ["structure", "align-z", source, "-o", draft.output]
        if draft.force:
            argv.append("--force")
        _execute_and_exit(ctx, argv)

    _run_form(
        ctx,
        header=lambda: [
            "Center along z",
            "Current settings:",
            _structure_summary_line(outer),
            _summary_line(
                f"  Output    = {draft.output}",
                keys=("Output structure",),
            ),
            _summary_line(
                f"  Overwrite = {'yes' if draft.force else 'no'}",
                keys=("Overwrite output",),
            ),
        ],
        fields=lambda: (
            _FormField("Output structure (ares.cell)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=execute,
        run_label="Center along z",
    )
