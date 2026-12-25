"""Result extraction and plotting CLI handlers."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ares_tools.ares.artifacts import (
    resolve_data_source,
    resolve_result_root,
)
from ares_tools.core.errors import (
    ArtifactError,
    FileIOError,
    InputError,
    UsageError,
)
from ares_tools.core.export import render_dataset
from ares_tools.core.fs import write_text
from ares_tools.core.units import HARTREE_TO_EV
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

from .common import _extract_output_targets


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
    if args.file is None and args.kind in PAO_PARAMETERIZED_PLOT_KINDS:
        return _plot_parameterized_pao(args, args.kind)
    kinds = (
        (PAO_KIND_ARTIFACTS[args.kind],)
        if args.kind is not None and args.kind in PAO_KIND_ARTIFACTS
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
    kind = args.kind if args.kind is not None else detect_pao_plot_kind(data_path)
    if kind not in PAO_ALL_PLOT_KINDS:
        raise InputError(
            f"cannot plot PAO result kind {kind!r}",
            hint="supported plot kinds: " + ", ".join(PAO_ALL_PLOT_KINDS),
        )
    default_name = f"pao_{kind.replace('-', '_')}.png"
    output_path, _ = resolve_image_path(args.output, default_name)
    if output_path == data_path.resolve():
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    if kind in {"bands", "bands-eigen"}:
        plot_pao_bands(
            read_bands(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind == "dos":
        plot_pao_dos(
            read_dos_total(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind == "eps":
        plot_pao_eps(
            read_pao_eps(data_path),
            output_path,
            show=args.show,
            force=args.force,
            component=args.component,
            part=args.part,
        )
    else:
        plot_pao_table(
            kind,
            read_pao_dataset(data_path),
            output_path,
            show=args.show,
            force=args.force,
            component=args.component,
            part=args.part,
            column=args.column,
            temperature=args.temperature,
            mu=args.mu,
        )
    return 0


def _plot_parameterized_pao(args: argparse.Namespace, kind: str) -> int:
    root = resolve_result_root(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
    )
    if root.config is None or root.document is None:
        raise InputError(
            f"PAO kind {kind!r} requires an input configuration",
            hint="pass --dir with ares.toml or --config FILE",
        )
    if kind == "cond":
        targets = parameterized_cond_targets(
            root.document,
            prefix=root.prefix,
            outdir=root.outdir,
            component=args.component,
            spin=args.spin,
        )
    else:
        targets = parameterized_linresp_targets(
            root.document,
            prefix=root.prefix,
            outdir=root.outdir,
            label=args.label,
        )
    missing = [path for _label, path in targets if not path.is_file()]
    if missing:
        raise ArtifactError(
            f"input requests PAO {kind} outputs that are missing: "
            + ", ".join(str(path) for path in missing),
            hint="rerun ares-pao or pass --file for an existing table",
        )
    output_path, _ = resolve_image_path(args.output, f"pao_{kind}.png")
    if any(output_path == path.resolve() for _label, path in targets):
        raise FileIOError(
            "refusing to overwrite the selected input artifact",
            hint="choose a different --output path",
        )
    series = [(label, read_pao_dataset(path)) for label, path in targets]
    plot_pao_parameterized(
        kind,
        series,
        output_path,
        show=args.show,
        force=args.force,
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
    if kind in {"phonon-spectrum", "phonon-spectrum-connected"}:
        plot_phonon_spectrum(
            read_phonon_spectrum(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    elif kind in {"phonon-dos", "phonon-dos-projected"}:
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
    elif kind == "alpha2f":
        plot_alpha2f(
            read_alpha2f(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    else:
        plot_epc_table(
            kind,
            read_epc_table(data_path),
            output_path,
            show=args.show,
            force=args.force,
        )
    return 0
