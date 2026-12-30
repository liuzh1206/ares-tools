"""Input-generation and configuration CLI handlers."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from ares_tools.ares.config import (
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
    build_epc_input,
    default_epc_output,
)
from ares_tools.ares.kpoints import (
    KPOINT_MODES,
)
from ares_tools.core.errors import (
    EXIT_INPUT,
    FileIOError,
    InputError,
    UsageError,
)
from ares_tools.core.fs import write_text

from ..options import _pao_model_options, _pao_property_overrides
from .common import _build_kpoints_from_args, _has_direct_kpoint_options, _print_notes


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
    raw_kpoints = args.kpoints_path
    direct_mode = raw_kpoints if raw_kpoints in KPOINT_MODES else None
    kpoints_path: str | None = None
    kpoints_fragment: dict[str, Any] | None = None
    source_paths: list[Path] = []
    notes: list[str] = []
    if direct_mode is not None:
        if direct_mode != "line":
            raise InputError(
                "pao properties only supports --kpoints line",
                hint=(
                    "use --kpoints line with --path/--path-file, or pass a [kpoints] "
                    "fragment file with mode = line"
                ),
            )
        structure_path = None
        if args.auto_path:
            structure_path = source_structure_path(args.source)
            if structure_path is None:
                raise InputError(
                    "--auto-path requires the source PAO input to reference a structure file",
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
                hint="pass --kpoints line with its options or a fragment FILE",
            )
        kpoints_path = raw_kpoints
    _path, notices = generate_pao_config(
        source_path=args.source,
        output_path=args.output,
        overrides=_pao_property_overrides(args) or None,
        kpoints_path=kpoints_path,
        kpoints_fragment=kpoints_fragment,
        protected_input_paths=source_paths,
        force=args.force,
        dry_run=args.dry_run,
    )
    _print_notes(notes)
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
