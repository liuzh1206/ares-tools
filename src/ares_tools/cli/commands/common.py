"""Shared helpers for CLI command handlers."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from ares_tools.ares.kpoints import (
    ase_auto_path,
    build_fragment,
    parse_generators,
    parse_manual_path,
    read_explicit_points,
    read_manual_path,
)
from ares_tools.ares.structures import read_structure
from ares_tools.core.errors import (
    FileIOError,
    InputError,
    UsageError,
)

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


def _unique_kind_list(
    values: Sequence[str] | None,
    default: Sequence[str],
) -> tuple[str, ...]:
    """Return selected result kinds in order without duplicates."""

    if not values:
        return tuple(default)
    return tuple(dict.fromkeys(values))


_OUTPUT_FILE_SUFFIXES = frozenset(
    {".png", ".pdf", ".svg", ".csv", ".tsv", ".dat", ".json", ".toml", ".yaml", ".yml"}
)


def _guard_input_overwrite(output_path: Path | None, data_path: Path) -> None:
    if output_path is not None and output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )


def _plot_style_kwargs(args: argparse.Namespace) -> dict[str, Any]:
    figsize = getattr(args, "figsize", None)
    return {
        "figsize": tuple(figsize) if figsize is not None else None,
        "dpi": getattr(args, "dpi", 300),
        "title": getattr(args, "title", None),
    }


def _multi_kind_output_directory(
    output: str | Path | None,
    *,
    action: str,
) -> Path:
    """Resolve the per-kind output directory for a multiple-result command."""

    if output == "-":
        raise UsageError(
            f"multiple kinds cannot write {action} to stdout",
            hint="pass -o DIR or omit -o to write files in the current directory",
        )
    if output is None:
        return Path.cwd()
    path = Path(output)
    if path.exists() and not path.is_dir():
        raise UsageError(
            f"multiple kinds need a directory for -o: {path}",
            hint="pass a directory, or omit -o to write files in the current directory",
        )
    if not path.exists() and path.suffix.lower() in _OUTPUT_FILE_SUFFIXES:
        raise UsageError(
            f"multiple kinds need a directory for -o: {path}",
            hint="pass a directory without a file suffix, or omit -o",
        )
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot create output directory {path}: {detail}",
            hint="check the output path and permissions",
        ) from error
    return path.resolve()


def _args_with_output(args: argparse.Namespace, output: Path) -> argparse.Namespace:
    """Copy an argument namespace with one explicit output path."""

    copied = argparse.Namespace(**vars(args))
    copied.output = str(output)
    return copied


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
