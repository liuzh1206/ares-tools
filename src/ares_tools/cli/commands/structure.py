"""Structure-editing CLI handler."""

from __future__ import annotations

import argparse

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
    UsageError,
)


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
