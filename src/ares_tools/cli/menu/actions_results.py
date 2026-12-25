"""Result extraction/plotting menu actions."""

from __future__ import annotations

from ares_tools.ares.artifacts import detect_data_prefix
from ares_tools.results.epc import EPC_KIND_ARTIFACTS, EPC_PLOT_KINDS
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.pao import PAO_ALL_PLOT_KINDS, PAO_KIND_ARTIFACTS

from .engine import (
    MenuContext,
    _ask_choice,
    _ask_clearable,
    _ask_text,
    _ask_yes_no,
    _execute_and_exit,
    _FormField,
    _run_form,
)
from .state import (
    BandsExtractDraft,
    BandsPlotDraft,
    DosExtractDraft,
    DosPlotDraft,
    OtherResultsDraft,
)
from .validators import _finite_float, _nonnegative_float


def _sync_prefix(
    draft: BandsExtractDraft | BandsPlotDraft | DosExtractDraft | DosPlotDraft | OtherResultsDraft,
    ctx: MenuContext,
    run_label: str,
) -> None:
    touched = ctx.field_touched.setdefault(run_label, set())
    if draft.prefix and "Prefix override (optional)" in touched:
        draft.prefix_ambiguous = False
        return
    prefix, candidates = detect_data_prefix(
        draft.directory,
        config=draft.config,
        outdir=draft.outdir,
    )
    draft.prefix = prefix
    draft.prefix_ambiguous = bool(candidates)


def _action_inspect(ctx: MenuContext) -> None:
    draft = ctx.inspect

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)

    def edit_json(_: MenuContext) -> None:
        draft.json_output = _ask_yes_no(
            "JSON output (machine-readable)?", default=draft.json_output
        )

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField("Prefix override (optional)", edit_prefix),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("JSON output (machine-readable)", edit_json),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label="Run inspection",
    )


def _action_bands_extract(ctx: MenuContext) -> None:
    draft = ctx.bands_extract
    run_label = "Extract bands"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_spin(_: MenuContext) -> None:
        draft.spin = _ask_choice("Spin (all/up/down)", ("all", "up", "down"), default=draft.spin)

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/dat/json)",
            ("csv", "tsv", "dat", "json"),
            default=draft.output_format,
        )

    def edit_wide(_: MenuContext) -> None:
        draft.wide = _ask_yes_no("Wide table output?", default=draft.wide)

    def edit_relative(_: MenuContext) -> None:
        draft.relative_to_fermi = _ask_yes_no(
            "Subtract scalar Fermi energy?", default=draft.relative_to_fermi
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable(
            "Output file (blank for stdout or default .dat name)", draft.output
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Spin (all/up/down)", edit_spin),
            _FormField("Format (csv/tsv/dat/json)", edit_format),
            _FormField("Wide table output", edit_wide),
            _FormField("Subtract scalar Fermi energy", edit_relative),
            _FormField("Output file (blank for stdout or default .dat name)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_bands_plot(ctx: MenuContext) -> None:
    draft = ctx.bands_plot
    run_label = "Plot bands"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for bands.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Output image (blank for bands.png)", edit_output),
            _FormField("Overwrite output", edit_force),
            _FormField("Show figure interactively", edit_show),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_dos_extract(ctx: MenuContext, kind: str) -> None:
    draft = ctx.dos_extract_total if kind == "total" else ctx.dos_extract_pdos
    run_label = f"Extract {kind} DOS"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_spin(_: MenuContext) -> None:
        draft.spin = _ask_choice("Spin (all/up/down)", ("all", "up", "down"), default=draft.spin)

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/dat/json)",
            ("csv", "tsv", "dat", "json"),
            default=draft.output_format,
        )

    def edit_wide(_: MenuContext) -> None:
        draft.wide = _ask_yes_no("Wide table output?", default=draft.wide)

    def edit_relative(_: MenuContext) -> None:
        draft.relative_to_fermi = _ask_yes_no(
            "Subtract scalar Fermi energy?", default=draft.relative_to_fermi
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable(
            "Output file (blank for stdout or default .dat name)", draft.output
        )

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    _run_form(
        ctx,
        header=lambda: draft.header_lines(kind),
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Spin (all/up/down)", edit_spin),
            _FormField("Format (csv/tsv/dat/json)", edit_format),
            _FormField("Wide table output", edit_wide),
            _FormField("Subtract scalar Fermi energy", edit_relative),
            _FormField("Output file (blank for stdout or default .dat name)", edit_output),
            _FormField("Overwrite output", edit_force),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv(kind)),
        run_label=run_label,
    )


def _action_dos_plot(ctx: MenuContext, kind: str) -> None:
    draft = ctx.dos_plot_total if kind == "total" else ctx.dos_plot_pdos
    run_label = f"Plot {kind} DOS"
    _sync_prefix(draft, ctx, run_label)

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for dos.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    _run_form(
        ctx,
        header=lambda: draft.header_lines(kind),
        fields=lambda: (
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
            _FormField("Output image (blank for dos.png)", edit_output),
            _FormField("Overwrite output", edit_force),
            _FormField("Show figure interactively", edit_show),
        ),
        execute=lambda: _execute_and_exit(ctx, draft.argv(kind)),
        run_label=run_label,
    )


def _action_dos_extract_total(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "total")


def _action_dos_extract_pdos(ctx: MenuContext) -> None:
    _action_dos_extract(ctx, "pdos")


def _action_dos_plot_total(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "total")


def _action_dos_plot_pdos(ctx: MenuContext) -> None:
    _action_dos_plot(ctx, "pdos")


def _other_kind_choices(family: str, action: str) -> tuple[str, ...]:
    if family == "pao":
        return tuple(PAO_KIND_ARTIFACTS) if action == "extract" else PAO_ALL_PLOT_KINDS
    if family == "epc":
        return tuple(EPC_KIND_ARTIFACTS) if action == "extract" else EPC_PLOT_KINDS
    return ()


def _action_other_results(
    ctx: MenuContext,
    draft: OtherResultsDraft,
    run_label: str,
) -> None:
    sync_prefix = draft.family in {"optics", "pao"}

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Result directory", default=draft.directory)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if sync_prefix and not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Result file (optional; blank uses directory lookup)", draft.source_file
        )

    def edit_kind(_: MenuContext) -> None:
        choices = _other_kind_choices(draft.family, draft.action)
        draft.kind = _ask_choice(
            "Result kind",
            choices,
            default=draft.kind if draft.kind in choices else choices[0],
        )

    def edit_format(_: MenuContext) -> None:
        draft.output_format = _ask_choice(
            "Format (csv/tsv/dat/json)",
            ("csv", "tsv", "dat", "json"),
            default=draft.output_format,
        )

    def edit_component(_: MenuContext) -> None:
        draft.component = _ask_choice(
            "Component (all/xx/yy/zz/xy/xz/yz)",
            ("all", *OPTICS_COMPONENTS),
            default=draft.component,
        )

    def edit_part(_: MenuContext) -> None:
        draft.part = _ask_choice(
            "Part (real/imag/both)",
            ("real", "imag", "both"),
            default=draft.part,
        )

    def edit_column(_: MenuContext) -> None:
        draft.column = _ask_clearable("Column (optional)", draft.column)

    def edit_temperature(_: MenuContext) -> None:
        draft.temperature = _ask_clearable(
            "Temperature in K (optional)",
            draft.temperature,
            _nonnegative_float("Temperature"),
        )

    def edit_mu(_: MenuContext) -> None:
        draft.mu = _ask_clearable(
            "Mu in table unit (optional)",
            draft.mu,
            lambda value: str(_finite_float(value, "Mu")),
        )

    def edit_spin(_: MenuContext) -> None:
        draft.spin = _ask_clearable(
            "Spin index (0/1; optional)",
            draft.spin,
            lambda value: value if value in {"0", "1"} else _bad_spin(),
        )

    def edit_label(_: MenuContext) -> None:
        draft.label = _ask_clearable("Linear-response label (optional)", draft.label)

    def edit_output(_: MenuContext) -> None:
        if draft.action == "extract":
            prompt = "Output file (blank for stdout)"
        else:
            prompt = "Output image (blank for default name)"
        draft.output = _ask_clearable(prompt, draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    def fields() -> tuple[_FormField, ...]:
        items: list[_FormField] = [
            _FormField("Result directory", edit_directory),
        ]
        if sync_prefix:
            items.extend(
                [
                    _FormField("Config file (optional; default ares.toml)", edit_config),
                    _FormField(
                        "Prefix override (optional)",
                        edit_prefix,
                        required=lambda: draft.prefix_ambiguous,
                    ),
                    _FormField("Outdir override (optional)", edit_outdir),
                ]
            )
        items.append(_FormField("Result file (optional; blank uses directory lookup)", edit_file))
        if _other_kind_choices(draft.family, draft.action):
            items.append(_FormField("Result kind", edit_kind))
        if draft.action == "extract":
            items.append(_FormField("Format (csv/tsv/dat/json)", edit_format))
        elif sync_prefix:
            items.extend(
                [
                    _FormField("Component (all/xx/yy/zz/xy/xz/yz)", edit_component),
                    _FormField("Part (real/imag/both)", edit_part),
                ]
            )
            if draft.family == "pao":
                items.extend(
                    [
                        _FormField("Column (optional)", edit_column),
                        _FormField("Temperature in K (optional)", edit_temperature),
                        _FormField("Mu in table unit (optional)", edit_mu),
                        _FormField("Spin index (0/1; optional)", edit_spin),
                        _FormField("Linear-response label (optional)", edit_label),
                    ]
                )
        if draft.action == "extract":
            items.append(_FormField("Output file (blank for stdout)", edit_output))
        else:
            items.append(_FormField("Output image (blank for default name)", edit_output))
        items.append(_FormField("Overwrite output", edit_force))
        if draft.action == "plot":
            items.append(_FormField("Show figure", edit_show))
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=lambda: _execute_and_exit(ctx, draft.argv()),
        run_label=run_label,
    )


def _action_optics_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_optics_extract, "Optics extract")


def _action_optics_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_optics_plot, "Optics plot")


def _action_pao_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_pao_extract, "PAO extract")


def _action_pao_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_pao_plot, "PAO plot")


def _action_epc_extract(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_epc_extract, "EPC extract")


def _action_epc_plot(ctx: MenuContext) -> None:
    _action_other_results(ctx, ctx.other_epc_plot, "EPC plot")


def _bad_spin() -> str:
    raise ValueError("Spin must be 0 or 1")
