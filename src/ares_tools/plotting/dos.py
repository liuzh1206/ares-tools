"""DOS/PDOS 图。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    finalize_figure,
    import_pyplot,
    resolve_image_path,
    validate_energy_window,
)
from ares_tools.results.dos import DosData, DosRow, PdosChannel, PdosData, PdosRow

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
) -> Path:
    """Plot ARES total DOS or projected DOS and save it to an image file."""

    if not data.rows:
        raise InputError("cannot plot empty DOS data")
    unit = validate_energy_window(
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=energy_unit,
    )
    output_path, image_format = resolve_image_path(output, "dos.png")
    pyplot = import_pyplot(show=show)
    rows = _filter_rows(
        data,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=unit,
    )
    if isinstance(data, DosData):
        figure = _plot_total(pyplot, data, rows)
    else:
        figure = _plot_projected(pyplot, data, rows)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _filter_rows(
    data: DosData | PdosData,
    *,
    energy_min: float | None,
    energy_max: float | None,
    energy_unit: str | None,
) -> tuple[DosRow | PdosRow, ...]:
    if energy_min is None and energy_max is None:
        return data.rows
    selected = []
    for row in data.rows:
        energy = row.energy_ha if energy_unit == "ha" else row.energy_ev
        if energy_min is not None and energy < energy_min:
            continue
        if energy_max is not None and energy > energy_max:
            continue
        selected.append(row)
    if not selected:
        raise InputError(
            "no DOS rows fall inside the selected energy window",
            hint="widen --energy-window or omit it",
        )
    return tuple(selected)


def _plot_total(pyplot: Any, data: DosData, rows: tuple[Any, ...]) -> Any:
    figure, axis = pyplot.subplots(figsize=(5.6, 4.8))
    energies = [row.energy_ev for row in rows]
    if data.nspin == 1:
        values = [row.dos_states_per_ev for row in rows]
        axis.plot(energies, values, linewidth=1.0)
        fermi = _dos_fermi_ev(data, 1)
        if fermi is not None:
            axis.axvline(fermi, color="0.35", linestyle="--", linewidth=0.8)
        axis.set_ylim(bottom=0.0)
    else:
        up_values = [row.dos_up_states_per_ev for row in rows]
        down_values = [row.dos_down_states_per_ev for row in rows]
        axis.plot(energies, up_values, linewidth=1.0, label=_spin_title(1))
        axis.plot(
            energies,
            [-value for value in down_values],
            linewidth=1.0,
            label=_spin_title(2),
        )
        for spin in (1, 2):
            fermi = _dos_fermi_ev(data, spin)
            if fermi is not None:
                axis.axvline(fermi, color="0.35", linestyle="--", linewidth=0.8)
        _center_y_axis(axis, [*up_values, *down_values])
        axis.axhline(0.0, color="0.8", linewidth=0.6, zorder=0)
        axis.legend(frameon=False)
    axis.set_xlabel("Energy (eV)")
    axis.set_ylabel("DOS (states/eV)")
    return figure


def _plot_projected(pyplot: Any, data: PdosData, rows: tuple[Any, ...]) -> Any:
    groups = _channel_groups(data)
    figure, axis = pyplot.subplots(figsize=(5.6, 5.0))
    energies = [row.energy_ev for row in rows]
    plotted: list[float] = []
    for spin, channels in groups:
        sign = -1.0 if spin == 2 else 1.0
        for position, channel in channels:
            values = [sign * row.channel_values[position] for row in rows]
            axis.plot(
                energies,
                values,
                linewidth=0.8,
                label=_channel_legend(channel),
            )
            plotted.extend(values)
    if data.channels:
        legend = axis.legend(
            fontsize=6,
            ncol=2 if len(data.channels) > 10 else 1,
            frameon=False,
            title="Spin up (+) / Spin down (-)" if _pdos_is_mirrored(groups) else None,
            title_fontsize=7,
        )
        if legend is not None:
            legend.get_title().set_fontsize(7)
    for spin, _channels in groups:
        fermi = _pdos_fermi_ev(data, spin)
        if fermi is not None:
            axis.axvline(fermi, color="0.35", linestyle="--", linewidth=0.8)
    if _pdos_is_mirrored(groups):
        _center_y_axis(axis, plotted)
        axis.axhline(0.0, color="0.8", linewidth=0.6, zorder=0)
    else:
        axis.set_ylim(bottom=0.0)
    axis.set_xlabel("Energy (eV)")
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
    axis.set_ylim(-maximum, maximum)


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


def _dos_fermi_ev(data: DosData, spin: int) -> float | None:
    if data.nspin == 2:
        return data.target_fermi_up_ev if spin == 1 else data.target_fermi_down_ev
    if data.target_fermi_energy_ev is not None:
        return data.target_fermi_energy_ev
    return data.source_fermi_energy_ev


def _pdos_fermi_ev(data: PdosData, spin: int | None) -> float | None:
    if spin == 1:
        return data.target_fermi_up_ev
    if spin == 2:
        return data.target_fermi_down_ev
    if data.target_fermi_energy_ev is not None:
        return data.target_fermi_energy_ev
    return data.source_fermi_energy_ev


def _spin_title(spin: int) -> str:
    if spin == 1:
        return "Spin up"
    if spin == 2:
        return "Spin down"
    return f"Spin {spin}"
