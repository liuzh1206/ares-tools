"""能带图。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    BAND_SPIN1_COLOR,
    BAND_SPIN2_COLOR,
    FERMI_LINE_COLOR,
    GUIDE_LINE_COLOR,
    HARTREE_TO_EV,
    finalize_figure,
    format_high_symmetry_label,
    import_pyplot,
    resolve_image_path,
    validate_energy_window,
)
from ares_tools.results.bands import BandData, BandRow, EigenData, EigenRow

__all__ = ["plot_bands"]


def plot_bands(
    data: BandData | EigenData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    energy_min: float | None = None,
    energy_max: float | None = None,
    fermi_energy_ha: float | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    """Plot an ARES band/eigen table, optionally clipped to a visible energy window."""

    if not data.rows:
        raise InputError("cannot plot empty band data")
    if energy_min is not None or energy_max is not None:
        validate_energy_window(
            energy_min=energy_min,
            energy_max=energy_max,
            energy_unit="ev",
        )
    output_path, image_format = resolve_image_path(output, "bands.png")
    pyplot = import_pyplot(show=show)
    spins = sorted({row.spin for row in data.rows})
    figure, axis = pyplot.subplots(figsize=(6.0, 4.8))
    is_band_path = isinstance(data, BandData)
    x_label = "" if is_band_path else "k index"
    node_positions = _node_positions(data) if isinstance(data, BandData) else {}
    fermi = fermi_energy_ha * HARTREE_TO_EV if fermi_energy_ha is not None else _fermi_ev(data)
    shifted = fermi is not None

    for spin in spins:
        _plot_bands_for_spin(
            axis,
            data,
            spin,
            is_band_path,
            fermi,
            _spin_color(spin),
            spin_label=_spin_label(spin) if len(spins) > 1 else None,
        )
    if len(spins) > 1:
        axis.legend(fontsize=9, frameon=False)
    if isinstance(data, BandData):
        _draw_nodes(axis, data, node_positions)
        _set_high_symmetry_ticks(axis, data, node_positions)
        axis.set_xlim(0.0, _max_path_coordinate(data))
    if energy_min is not None or energy_max is not None:
        axis.set_ylim(energy_min, energy_max)
    if fermi is not None:
        axis.axhline(
            0.0, color=FERMI_LINE_COLOR, linestyle="--", linewidth=0.9, alpha=0.85, zorder=1
        )
    axis.set_xlabel(x_label)
    axis.set_ylabel(r"$E - E_{\mathrm{F}}$ (eV)" if shifted else "Energy (eV)")
    figure.tight_layout(pad=0.8)
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
        y_tick_marks=True,
        figsize=figsize,
        dpi=dpi,
        title=title,
    )


def _plot_bands_for_spin(
    axis: Any,
    data: BandData | EigenData,
    spin: int,
    is_band_path: bool,
    fermi: float | None,
    color: str,
    *,
    spin_label: str | None = None,
) -> None:
    bands: dict[int, list[BandRow | EigenRow]] = {}
    for row in data.rows:
        if row.spin == spin:
            bands.setdefault(row.band_index, []).append(row)
    for position, band_index in enumerate(sorted(bands)):
        band_rows = sorted(bands[band_index], key=lambda row: row.k_index)
        x_values = [row.path_coordinate if is_band_path else row.k_index for row in band_rows]
        y_values = [
            row.eigenvalue_ev - fermi if fermi is not None else row.eigenvalue_ev
            for row in band_rows
        ]
        axis.plot(
            x_values,
            y_values,
            color=color,
            linewidth=1.25,
            marker="." if not is_band_path else None,
            markersize=3.0,
            label=spin_label if position == 0 else None,
        )


def _spin_color(spin: int) -> str:
    """Use charcoal black for spin 1 and crimson red for spin 2 in the shared band axis."""

    return BAND_SPIN2_COLOR if spin == 2 else BAND_SPIN1_COLOR


def _spin_label(spin: int) -> str:
    if spin == 1:
        return "Spin up"
    if spin == 2:
        return "Spin down"
    return f"Spin {spin}"


def _draw_nodes(
    axis: Any,
    data: BandData,
    node_positions: dict[int, float],
) -> None:
    for node in data.nodes:
        position = node_positions.get(node.k_index)
        if position is None:
            continue
        axis.axvline(position, color=GUIDE_LINE_COLOR, linewidth=0.7, zorder=0)


def _set_high_symmetry_ticks(
    axis: Any,
    data: BandData,
    node_positions: dict[int, float],
) -> None:
    positions: list[float] = []
    labels: list[str] = []
    for node in sorted(data.nodes, key=lambda item: item.k_index):
        position = node_positions.get(node.k_index)
        if position is None or not node.label:
            continue
        positions.append(position)
        labels.append(format_high_symmetry_label(node.label))
    if positions:
        axis.set_xticks(positions)
        axis.set_xticklabels(labels)


def _max_path_coordinate(data: BandData) -> float:
    return max((row.path_coordinate for row in data.rows), default=0.0)


def _node_positions(data: BandData) -> dict[int, float]:
    positions: dict[int, float] = {}
    for row in data.rows:
        positions.setdefault(row.k_index, row.path_coordinate)
    return positions


def _fermi_ev(data: BandData | EigenData) -> float | None:
    if isinstance(data, EigenData):
        if data.fermi_energy_ev is not None:
            return data.fermi_energy_ev
        if data.fermi_energy_ha is not None:
            return data.fermi_energy_ha * HARTREE_TO_EV
        return None
    if data.fermi_energy_ha is not None:
        return data.fermi_energy_ha * HARTREE_TO_EV
    if data.fermi_up_ha is not None and data.fermi_down_ha is not None:
        return (data.fermi_up_ha + data.fermi_down_ha) / 2 * HARTREE_TO_EV
    return None
