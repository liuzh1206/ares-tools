"""Result extraction/plotting menu actions."""

from __future__ import annotations

from pathlib import Path

from ares_tools.ares.artifacts import detect_data_prefix
from ares_tools.ares.epc import EpcInput, epc_input_summary
from ares_tools.ares.input_state import effective_input_document, load_input_state
from ares_tools.ares.postprocess import (
    available_bands_kinds,
    available_dos_kinds,
    available_epc_kinds,
    available_optics_kinds,
    available_pao_kinds,
)
from ares_tools.core.errors import AresToolsError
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
    InspectDraft,
    OtherResultsDraft,
    _format_kind_selection,
    _parse_kind_selection,
)
from .validators import _finite_float, _nonnegative_float, _positive_float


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
    if (
        draft.config or (Path(draft.directory).resolve() / "ares.toml").is_file()
    ) and "Outdir override (optional)" not in touched:
        draft.outdir = None
    elif (
        prefix
        and not candidates
        and draft.config is None
        and not (Path(draft.directory).resolve() / "ares.toml").is_file()
        and "Outdir override (optional)" not in touched
    ):
        draft.outdir = draft.directory


def _sync_config_outdir(
    draft: (
        InspectDraft
        | BandsExtractDraft
        | BandsPlotDraft
        | DosExtractDraft
        | DosPlotDraft
        | OtherResultsDraft
    ),
) -> None:
    """Read the selected input's outdir into the summary without overwriting Run dir."""

    config_path = (
        Path(draft.config).resolve()
        if draft.config
        else (Path(draft.directory).resolve() / "ares.toml")
    )
    if not config_path.is_file():
        draft.config_outdir = None
        return
    try:
        state = load_input_state(config_path)
    except AresToolsError:
        draft.config_outdir = None
        return
    draft.config_outdir = str(state.outdir_path)


_RESULT_FAMILY_LABELS = {
    "bands": "bands",
    "dos": "DOS",
    "optics": "optics",
    "pao": "PAO",
    "epc": "EPC",
}


def _result_family_kinds(
    family: str,
    action: str,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if family == "bands":
        return ("bands", "eigen"), ()
    if family == "dos":
        return ("total", "pdos"), ("total",)
    if family == "optics":
        return ("optics",), ("optics",)
    if family == "pao":
        canonical = tuple(PAO_KIND_ARTIFACTS) if action == "extract" else PAO_ALL_PLOT_KINDS
        return canonical, ("bands",)
    if family == "epc":
        canonical = tuple(EPC_KIND_ARTIFACTS) if action == "extract" else EPC_PLOT_KINDS
        return canonical, ("phonon-spectrum",)
    return (), ()


def _result_input_snapshot(
    family: str,
    action: str,
    directory: str,
    config: str | None,
) -> tuple[tuple[str, ...], str] | None:
    if family == "epc":
        if not config:
            return None
        path = Path(config).resolve()
        if not path.is_file():
            return None
        input_file = EpcInput.load(path)
        canonical, _ = _result_family_kinds(family, action)
        enabled = available_epc_kinds(input_file)
        return tuple(kind for kind in canonical if kind in enabled), epc_input_summary(input_file)
    base = Path(directory).resolve()
    path = Path(config).resolve() if config else base / "ares.toml"
    if not path.is_file():
        return None
    state = load_input_state(path)
    effective = effective_input_document(state)
    loaders = {
        "bands": available_bands_kinds,
        "dos": available_dos_kinds,
        "optics": available_optics_kinds,
        "pao": available_pao_kinds,
    }
    loader = loaders.get(family)
    if loader is None:
        return None
    canonical, _ = _result_family_kinds(family, action)
    enabled = loader(effective)
    return tuple(kind for kind in canonical if kind in enabled), state.summary()


def _sync_result_kinds(
    draft: BandsExtractDraft | BandsPlotDraft | DosExtractDraft | DosPlotDraft | OtherResultsDraft,
    family: str,
    action: str,
) -> None:
    canonical, defaults = _result_family_kinds(family, action)
    if draft.source_file:
        available = canonical
        derived = False
        summary: str | None = None
        note: str | None = None
    else:
        try:
            snapshot = _result_input_snapshot(
                family,
                action,
                draft.directory,
                draft.config,
            )
        except AresToolsError as error:
            available = ()
            derived = True
            summary = None
            note = error.message
            if error.hint:
                note += f" ({error.hint})"
        else:
            if snapshot is None:
                available = canonical
                derived = False
                summary = None
                note = None
            else:
                available, summary = snapshot
                derived = True
                note = (
                    None
                    if available
                    else (
                        "input enables no supported "
                        f"{_RESULT_FAMILY_LABELS.get(family, family)} results"
                    )
                )
    changed = (available, derived) != (draft.available, draft.input_derived)
    draft.available = available
    draft.input_derived = derived
    draft.input_summary = summary
    draft.input_note = note
    if changed:
        draft.kinds = tuple(available) if derived else tuple(defaults)
    else:
        draft.kinds = tuple(kind for kind in draft.kinds if kind in available)
    if (
        isinstance(draft, OtherResultsDraft)
        and draft.family == "pao"
        and draft.action == "plot"
        and draft.kinds
        and not any(kind in {"eps", "sigma"} for kind in draft.kinds)
    ):
        draft.yscale = "linear"
        draft.linthresh = None


def _ask_result_kinds(
    prompt: str,
    available: tuple[str, ...],
    current: tuple[str, ...],
    *,
    allow_empty: bool = False,
) -> tuple[str, ...]:
    option_lines = "\n".join(f"  {index}. {kind}" for index, kind in enumerate(available, start=1))
    current_text = _format_kind_selection(current, available)

    def validate(value: str) -> str:
        kinds = _parse_kind_selection(value, available)
        if not kinds and not allow_empty:
            raise ValueError("choose at least one result kind")
        return _format_kind_selection(kinds, available)

    title = prompt + (" (blank = auto)" if allow_empty else "")
    selected = _ask_clearable(
        title + "\n" + option_lines + "\n  Enter numbers/ranges or names (e.g. 1,2 or 1-3).",
        current_text or None,
        validate,
    )
    if selected is None:
        return ()
    return _parse_kind_selection(selected, available)


def _input_kind_error(
    draft: BandsExtractDraft | BandsPlotDraft | DosExtractDraft | DosPlotDraft | OtherResultsDraft,
) -> str | None:
    if draft.input_derived and not draft.available:
        return draft.input_note or "the input enables no supported results"
    return None


def _action_inspect(ctx: MenuContext) -> None:
    draft = ctx.inspect

    def sync() -> None:
        _sync_config_outdir(draft)

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        sync()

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

    def sync() -> None:
        _sync_prefix(draft, ctx, run_label)
        _sync_config_outdir(draft)
        _sync_result_kinds(draft, "bands", "extract")

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        sync()

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            sync()

    def edit_outdir(_: MenuContext) -> None:
        previous = draft.outdir
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if draft.outdir != previous:
            ctx.field_touched.setdefault(run_label, set()).add("Outdir override (optional)")
        sync()

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )
        _sync_result_kinds(draft, "bands", "extract")

    def edit_kinds(_: MenuContext) -> None:
        draft.kinds = _ask_result_kinds(
            "Result kinds",
            draft.available,
            draft.kinds,
            allow_empty=True,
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

    def execute() -> None:
        error = _input_kind_error(draft)
        if error:
            ctx.screen.error(error, hint="edit the Config file or set a result file.")
            return
        if draft.source_file and len(draft.kinds) > 1:
            ctx.screen.error(
                "An explicit result file supports one result kind.",
                hint="select one result kind or clear the Result file.",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    def fields() -> tuple[_FormField, ...]:
        items = [
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
        ]
        if draft.available:
            items.append(_FormField("Result kinds", edit_kinds))
        items.extend(
            [
                _FormField("Spin (all/up/down)", edit_spin),
                _FormField("Format (csv/tsv/dat/json)", edit_format),
                _FormField("Wide table output", edit_wide),
                _FormField("Subtract scalar Fermi energy", edit_relative),
                _FormField("Output file (blank for stdout or default .dat name)", edit_output),
                _FormField("Overwrite output", edit_force),
            ]
        )
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label=run_label,
    )


def _action_bands_plot(ctx: MenuContext) -> None:
    draft = ctx.bands_plot
    run_label = "Plot bands"

    def sync() -> None:
        _sync_prefix(draft, ctx, run_label)
        _sync_config_outdir(draft)
        _sync_result_kinds(draft, "bands", "plot")

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        sync()

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            sync()

    def edit_outdir(_: MenuContext) -> None:
        previous = draft.outdir
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if draft.outdir != previous:
            ctx.field_touched.setdefault(run_label, set()).add("Outdir override (optional)")
        sync()

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Eigen/bands file (optional; blank uses config/outdir/report)", draft.source_file
        )
        _sync_result_kinds(draft, "bands", "plot")

    def edit_kinds(_: MenuContext) -> None:
        draft.kinds = _ask_result_kinds(
            "Result kinds",
            draft.available,
            draft.kinds,
            allow_empty=True,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for bands.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    def execute() -> None:
        error = _input_kind_error(draft)
        if error:
            ctx.screen.error(error, hint="edit the Config file or set a result file.")
            return
        if draft.source_file and len(draft.kinds) > 1:
            ctx.screen.error(
                "An explicit result file supports one result kind.",
                hint="select one result kind or clear the Result file.",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    def fields() -> tuple[_FormField, ...]:
        items = [
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("Eigen/bands file (optional; blank uses config/outdir/report)", edit_file),
        ]
        if draft.available:
            items.append(_FormField("Result kinds", edit_kinds))
        items.extend(
            [
                _FormField("Output image (blank for bands.png)", edit_output),
                _FormField("Overwrite output", edit_force),
                _FormField("Show figure interactively", edit_show),
            ]
        )
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label=run_label,
    )


def _action_dos_extract(ctx: MenuContext) -> None:
    draft = ctx.dos_extract
    run_label = "Extract DOS/PDOS"

    def sync() -> None:
        _sync_prefix(draft, ctx, run_label)
        _sync_config_outdir(draft)
        _sync_result_kinds(draft, "dos", "extract")

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        sync()

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            sync()

    def edit_outdir(_: MenuContext) -> None:
        previous = draft.outdir
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if draft.outdir != previous:
            ctx.field_touched.setdefault(run_label, set()).add("Outdir override (optional)")
        sync()

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )
        _sync_result_kinds(draft, "dos", "extract")

    def edit_kinds(_: MenuContext) -> None:
        draft.kinds = _ask_result_kinds(
            "Result kinds",
            draft.available,
            draft.kinds,
            allow_empty=False,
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

    def execute() -> None:
        error = _input_kind_error(draft)
        if error:
            ctx.screen.error(error, hint="edit the Config file or set a result file.")
            return
        if not draft.kinds:
            ctx.screen.error(
                "At least one DOS result kind is required.",
                hint="choose Result kinds.",
            )
            return
        if draft.source_file and len(draft.kinds) > 1:
            ctx.screen.error(
                "An explicit result file supports one result kind.",
                hint="select one result kind or clear the Result file.",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    def fields() -> tuple[_FormField, ...]:
        items = [
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
        ]
        if draft.available:
            items.append(_FormField("Result kinds", edit_kinds))
        items.extend(
            [
                _FormField("Spin (all/up/down)", edit_spin),
                _FormField("Format (csv/tsv/dat/json)", edit_format),
                _FormField("Wide table output", edit_wide),
                _FormField("Subtract scalar Fermi energy", edit_relative),
                _FormField("Output file (blank for stdout or default .dat name)", edit_output),
                _FormField("Overwrite output", edit_force),
            ]
        )
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label=run_label,
    )


def _action_dos_plot(ctx: MenuContext) -> None:
    draft = ctx.dos_plot
    run_label = "Plot DOS/PDOS"

    def sync() -> None:
        _sync_prefix(draft, ctx, run_label)
        _sync_config_outdir(draft)
        _sync_result_kinds(draft, "dos", "plot")

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory (ARES output folder)", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable("Config file (optional; default ares.toml)", draft.config)
        sync()

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if not draft.prefix:
            sync()

    def edit_outdir(_: MenuContext) -> None:
        previous = draft.outdir
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if draft.outdir != previous:
            ctx.field_touched.setdefault(run_label, set()).add("Outdir override (optional)")
        sync()

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "DOS/PDOS file (optional; blank uses config/outdir/report)", draft.source_file
        )
        _sync_result_kinds(draft, "dos", "plot")

    def edit_kinds(_: MenuContext) -> None:
        draft.kinds = _ask_result_kinds(
            "Result kinds",
            draft.available,
            draft.kinds,
            allow_empty=False,
        )

    def edit_output(_: MenuContext) -> None:
        draft.output = _ask_clearable("Output image (blank for dos.png)", draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    def execute() -> None:
        error = _input_kind_error(draft)
        if error:
            ctx.screen.error(error, hint="edit the Config file or set a result file.")
            return
        if not draft.kinds:
            ctx.screen.error(
                "At least one DOS result kind is required.",
                hint="choose Result kinds.",
            )
            return
        if draft.source_file and len(draft.kinds) > 1:
            ctx.screen.error(
                "An explicit result file supports one result kind.",
                hint="select one result kind or clear the Result file.",
            )
            return
        _execute_and_exit(ctx, draft.argv())

    def fields() -> tuple[_FormField, ...]:
        items = [
            _FormField("Run directory (ARES output folder)", edit_directory),
            _FormField("Config file (optional; default ares.toml)", edit_config),
            _FormField(
                "Prefix override (optional)",
                edit_prefix,
                required=lambda: draft.prefix_ambiguous,
            ),
            _FormField("Outdir override (optional)", edit_outdir),
            _FormField("DOS/PDOS file (optional; blank uses config/outdir/report)", edit_file),
        ]
        if draft.available:
            items.append(_FormField("Result kinds", edit_kinds))
        items.extend(
            [
                _FormField("Output image (blank for dos.png)", edit_output),
                _FormField("Overwrite output", edit_force),
                _FormField("Show figure interactively", edit_show),
            ]
        )
        return tuple(items)

    _run_form(
        ctx,
        header=draft.header_lines,
        fields=fields,
        execute=execute,
        run_label=run_label,
    )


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
    kind_choices = _other_kind_choices(draft.family, draft.action)
    config_label = (
        "EPC input file (optional)"
        if draft.family == "epc"
        else "Config file (optional; default ares.toml)"
    )

    def sync() -> None:
        if sync_prefix:
            _sync_prefix(draft, ctx, run_label)
            _sync_config_outdir(draft)
        _sync_result_kinds(draft, draft.family, draft.action)

    sync()

    def edit_directory(_: MenuContext) -> None:
        draft.directory = _ask_text("Run directory", default=draft.directory)
        sync()

    def edit_config(_: MenuContext) -> None:
        draft.config = _ask_clearable(config_label, draft.config)
        sync()

    def edit_prefix(_: MenuContext) -> None:
        draft.prefix = _ask_clearable("Prefix override (optional)", draft.prefix)
        draft.prefix_ambiguous = False
        if sync_prefix and not draft.prefix:
            _sync_prefix(draft, ctx, run_label)

    def edit_outdir(_: MenuContext) -> None:
        previous = draft.outdir
        draft.outdir = _ask_clearable("Outdir override (optional)", draft.outdir)
        if draft.outdir != previous:
            ctx.field_touched.setdefault(run_label, set()).add("Outdir override (optional)")
        sync()

    def edit_file(_: MenuContext) -> None:
        draft.source_file = _ask_clearable(
            "Result file (optional; blank uses directory lookup)", draft.source_file
        )
        _sync_result_kinds(draft, draft.family, draft.action)

    def edit_kinds(_: MenuContext) -> None:
        draft.kinds = _ask_result_kinds(
            "Result kinds",
            draft.available,
            draft.kinds,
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

    def edit_yscale(_: MenuContext) -> None:
        draft.yscale = _ask_choice(
            "Y scale (linear/log/symlog)",
            ("linear", "log", "symlog"),
            default=draft.yscale,
        )
        if draft.yscale != "symlog":
            draft.linthresh = None

    def edit_linthresh(_: MenuContext) -> None:
        draft.linthresh = _ask_clearable(
            "Symlog linthresh (optional; default 0.1)",
            draft.linthresh,
            _positive_float("Symlog linthresh"),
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
        if len(draft.kinds) > 1 and draft.action == "extract":
            prompt = "Output directory (blank for default files)"
        elif len(draft.kinds) > 1:
            prompt = "Output directory (blank for default names)"
        elif draft.action == "extract":
            prompt = "Output file (blank for stdout)"
        else:
            prompt = "Output image (blank for default name)"
        draft.output = _ask_clearable(prompt, draft.output)

    def edit_force(_: MenuContext) -> None:
        draft.force = _ask_yes_no("Overwrite existing output if needed?", default=draft.force)

    def edit_show(_: MenuContext) -> None:
        draft.show = _ask_yes_no("Show figure interactively?", default=draft.show)

    selector_fields = {
        "component": _FormField("Component (all/xx/yy/zz/xy/xz/yz)", edit_component),
        "part": _FormField("Part (real/imag/both)", edit_part),
        "yscale": _FormField("Y scale (linear/log/symlog)", edit_yscale),
        "linthresh": _FormField("Symlog linthresh (optional; default 0.1)", edit_linthresh),
        "column": _FormField("Column (optional)", edit_column),
        "temperature": _FormField("Temperature in K (optional)", edit_temperature),
        "mu": _FormField("Mu in table unit (optional)", edit_mu),
        "spin": _FormField("Spin index (0/1; optional)", edit_spin),
        "label": _FormField("Linear-response label (optional)", edit_label),
    }

    def execute() -> None:
        error = _input_kind_error(draft)
        if error:
            ctx.screen.error(error, hint="edit the Config file or set a result file.")
            return
        if draft.family in {"pao", "epc"}:
            if not draft.kinds and not draft.source_file:
                ctx.screen.error(
                    "At least one result kind is required.",
                    hint="choose Result kinds.",
                )
                return
            if draft.source_file and len(draft.kinds) > 1:
                ctx.screen.error(
                    "An explicit result file supports one result kind.",
                    hint="select one result kind or clear the Result file.",
                )
                return
        _execute_and_exit(ctx, draft.argv())

    def fields() -> tuple[_FormField, ...]:
        items: list[_FormField] = [
            _FormField("Run directory", edit_directory),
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
        elif draft.family == "epc":
            items.append(_FormField("EPC input file (optional)", edit_config))
        items.append(_FormField("Result file (optional; blank uses directory lookup)", edit_file))
        if kind_choices and draft.available:
            items.append(_FormField("Result kinds", edit_kinds))
        if draft.action == "extract":
            items.append(_FormField("Format (csv/tsv/dat/json)", edit_format))
        elif sync_prefix:
            items.extend(
                selector_fields[name]
                for name in draft.plot_selector_fields()
                if name != "linthresh" or draft.yscale == "symlog"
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
        execute=execute,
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
