"""DOS/PDOS 图。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    FERMI_LINE_COLOR,
    HARTREE_TO_EV,
    SCIENTIFIC_PALETTE,
    ZERO_LINE_COLOR,
    apply_palette,
    finalize_figure,
    import_pyplot,
    resolve_image_path,
    validate_energy_window,
)
from ares_tools.results.dos import DosData, PdosChannel, PdosData

__all__ = ["plot_dos"]


def plot_dos(
    data: DosData | PdosData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    energy_min: float | None = None,
    energy_max: float | None = None,
    energy_unit: str | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    """Plot ARES total DOS or projected DOS and save it to an image file."""

    if not data.rows:
        raise InputError("cannot plot empty DOS data")
    has_window = energy_min is not None or energy_max is not None
    effective_unit = "ev" if (has_window and energy_unit is None) else energy_unit
    unit = validate_energy_window(
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=effective_unit,
    )
    window_ev = _window_bounds_ev(
        data,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=unit,
    )
    output_path, image_format = resolve_image_path(output, "dos.png")
    pyplot = import_pyplot(show=show)
    if isinstance(data, DosData):
        figure = _plot_total(pyplot, data, window_ev)
    else:
        figure = _plot_projected(pyplot, data, window_ev)
    figure.tight_layout(pad=0.8)
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
        figsize=figsize,
        dpi=dpi,
        title=title,
    )


def _window_bounds_ev(
    data: DosData | PdosData,
    *,
    energy_min: float | None,
    energy_max: float | None,
    energy_unit: str | None,
) -> tuple[float | None, float | None]:
    if energy_min is None and energy_max is None:
        return None, None
    if energy_unit == "ha":
        low = energy_min * HARTREE_TO_EV if energy_min is not None else None
        high = energy_max * HARTREE_TO_EV if energy_max is not None else None
    else:
        low = energy_min
        high = energy_max
    fermi = _dos_fermi_ev(data) if isinstance(data, DosData) else _pdos_fermi_ev(data)
    shift = fermi if fermi is not None else 0.0
    inside = False
    for row in data.rows:
        x_value = row.energy_ev - shift
        if low is not None and x_value < low:
            continue
        if high is not None and x_value > high:
            continue
        inside = True
        break
    if not inside:
        raise InputError(
            "no DOS rows fall inside the selected energy window",
            hint="widen --energy-window or omit it",
        )
    return low, high


def _apply_window(
    axis: Any,
    window_ev: tuple[float | None, float | None],
) -> None:
    low, high = window_ev
    if low is None and high is None:
        return
    axis.set_xlim(left=low, right=high)


def _plot_total(
    pyplot: Any,
    data: DosData,
    window_ev: tuple[float | None, float | None],
) -> Any:
    figure, axis = pyplot.subplots(figsize=(6.2, 4.6))
    apply_palette(axis)
    axis.margins(x=0)
    fermi = _dos_fermi_ev(data)
    shift = fermi if fermi is not None else 0.0
    energies = [row.energy_ev - shift for row in data.rows]
    if data.nspin == 1:
        values = [row.dos_states_per_ev for row in data.rows]
        axis.plot(energies, values, color=SCIENTIFIC_PALETTE[0], linewidth=1.35)
        axis.fill_between(energies, 0.0, values, color=SCIENTIFIC_PALETTE[0], alpha=0.14)
        max_val = max((abs(value) for value in values), default=0.0)
        axis.set_ylim(bottom=0.0, top=(max_val * 1.08 if max_val > 0.0 else 1.0))
    else:
        if any(
            row.dos_up_states_per_ev is None or row.dos_down_states_per_ev is None
            for row in data.rows
        ):
            raise InputError("spin-polarized DOS data is missing up/down components")
        up_values = [float(row.dos_up_states_per_ev) for row in data.rows]
        down_values = [-float(row.dos_down_states_per_ev) for row in data.rows]
        axis.plot(
            energies,
            up_values,
            color=SCIENTIFIC_PALETTE[0],
            linewidth=1.35,
            label=_spin_title(1),
        )
        axis.fill_between(energies, 0.0, up_values, color=SCIENTIFIC_PALETTE[0], alpha=0.14)
        axis.plot(
            energies,
            down_values,
            color=SCIENTIFIC_PALETTE[1],
            linewidth=1.35,
            label=_spin_title(2),
        )
        axis.fill_between(energies, 0.0, down_values, color=SCIENTIFIC_PALETTE[1], alpha=0.14)
        _center_y_axis(axis, [*up_values, *(-value for value in down_values)])
        axis.axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.75, zorder=0)
        axis.legend(fontsize=9, frameon=False)
    if fermi is not None:
        axis.axvline(
            0.0,
            color=FERMI_LINE_COLOR,
            linestyle="--",
            linewidth=0.9,
            alpha=0.85,
        )
    _apply_window(axis, window_ev)
    axis.set_xlabel(r"$E - E_{\mathrm{F}}$ (eV)" if fermi is not None else "Energy (eV)")
    axis.set_ylabel("DOS (states/eV)")
    return figure


def _plot_projected(
    pyplot: Any,
    data: PdosData,
    window_ev: tuple[float | None, float | None],
) -> Any:
    groups = _channel_groups(data)
    figure, axis = pyplot.subplots(figsize=(6.6, 4.8))
    apply_palette(axis)
    axis.margins(x=0)
    fermi = _pdos_fermi_ev(data)
    shift = fermi if fermi is not None else 0.0
    energies = [row.energy_ev - shift for row in data.rows]
    plotted: list[float] = []
    for spin, channels in groups:
        sign = -1.0 if spin == 2 else 1.0
        for position, channel in channels:
            values = [sign * row.channel_values[position] for row in data.rows]
            (line,) = axis.plot(
                energies,
                values,
                linewidth=1.15,
                label=_channel_legend(channel),
            )
            if len(data.channels) <= 8:
                axis.fill_between(
                    energies,
                    0.0,
                    values,
                    color=line.get_color(),
                    alpha=0.08,
                )
            plotted.extend(values)
    if data.channels:
        channel_count = len(data.channels)
        legend_kwargs: dict[str, Any] = {
            "fontsize": 8,
            "frameon": False,
            "title": "Spin up (+) / Spin down (-)" if _pdos_is_mirrored(groups) else None,
            "title_fontsize": 8.5,
        }
        if channel_count > 6:
            legend_kwargs.update(
                {
                    "bbox_to_anchor": (1.02, 1.0),
                    "loc": "upper left",
                    "borderaxespad": 0.0,
                    "ncol": 1 if channel_count <= 14 else 2,
                }
            )
        else:
            legend_kwargs["ncol"] = 1
        legend = axis.legend(**legend_kwargs)
        if legend is not None:
            legend.get_title().set_fontsize(8.5)
    if fermi is not None:
        axis.axvline(
            0.0,
            color=FERMI_LINE_COLOR,
            linestyle="--",
            linewidth=0.9,
            alpha=0.85,
        )
    if _pdos_is_mirrored(groups):
        _center_y_axis(axis, plotted)
        axis.axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.75, zorder=0)
    else:
        max_val = max((abs(value) for value in plotted), default=0.0)
        axis.set_ylim(bottom=0.0, top=(max_val * 1.08 if max_val > 0.0 else 1.0))
    _apply_window(axis, window_ev)
    axis.set_xlabel(r"$E - E_{\mathrm{F}}$ (eV)" if fermi is not None else "Energy (eV)")
    axis.set_ylabel("PDOS (states/eV)")
    return figure


def _pdos_is_mirrored(
    groups: tuple[tuple[int | None, tuple[tuple[int, PdosChannel], ...]], ...],
) -> bool:
    return any(spin == 2 for spin, _channels in groups)


def _center_y_axis(axis: Any, values: list[float]) -> None:
    maximum = max((abs(value) for value in values), default=0.0)
    if maximum == 0.0:
        maximum = 1.0
    limit = maximum * 1.08
    axis.set_ylim(-limit, limit)


def _channel_groups(
    data: PdosData,
) -> tuple[tuple[int | None, tuple[tuple[int, PdosChannel], ...]], ...]:
    indexed = tuple(enumerate(data.channels))
    if data.nspin == 2 and all(channel.s_z is not None for channel in data.channels):
        if all(channel.s_z not in (None, 0.0) for channel in data.channels):
            groups: dict[int, list[tuple[int, PdosChannel]]] = {}
            for position, channel in indexed:
                s_z = channel.s_z
                if s_z is None:
                    return ((None, indexed),)
                spin = 1 if s_z > 0.0 else 2
                groups.setdefault(spin, []).append((position, channel))
            return tuple((spin, tuple(groups[spin])) for spin in sorted(groups))
    return ((None, indexed),)


def _channel_legend(channel: PdosChannel) -> str:
    if channel.label:
        return f"{channel.label} (channel {channel.channel})"
    return f"channel {channel.channel}"


def _dos_fermi_ev(data: DosData) -> float | None:
    if data.target_fermi_energy_ev is not None:
        return data.target_fermi_energy_ev
    return data.source_fermi_energy_ev


def _pdos_fermi_ev(data: PdosData) -> float | None:
    if data.target_fermi_energy_ev is not None:
        return data.target_fermi_energy_ev
    return data.source_fermi_energy_ev


def _spin_title(spin: int) -> str:
    if spin == 1:
        return "Spin up"
    if spin == 2:
        return "Spin down"
    return f"Spin {spin}"
