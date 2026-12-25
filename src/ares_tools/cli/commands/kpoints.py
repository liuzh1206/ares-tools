"""K-point generation CLI handler."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ares_tools.ares.kpoints import (
    ase_auto_path,
    build_fragment,
    parse_generators,
    parse_manual_path,
    read_explicit_points,
    read_manual_path,
    render_fragment,
)
from ares_tools.ares.structures import read_structure
from ares_tools.core.errors import (
    FileIOError,
    InputError,
)
from ares_tools.core.fs import write_text

from .common import _print_notes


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
