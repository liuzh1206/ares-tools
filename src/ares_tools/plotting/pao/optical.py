"""PAO optical and spectroscopy plots."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import OPTICS_IMAG_COLOR as _IMAG_COLOR
from ares_tools.plotting._common import OPTICS_REAL_COLOR as _REAL_COLOR
from ares_tools.plotting._common import (
    SCIENTIFIC_PALETTE,
    ZERO_LINE_COLOR,
    apply_palette,
    import_pyplot,
    resolve_image_path,
)
from ares_tools.plotting.optics import _plot_component_panels
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.pao import PaoEpsData

from ._helpers import (
    _DIAGONAL_COMPONENTS,
    _PARTS,
    _TENSOR_COMPONENTS,
    _axis_label,
    _column_index,
    _column_names,
    _finalize_figure,
    _number,
    _pretty_label,
    _values,
)


def plot_pao_eps(
    data: PaoEpsData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    component: str = "all",
    part: str = "both",
    yscale: str = "linear",
    linthresh: float | None = None,
    diagonal_only: bool = False,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    """Plot one or all components of a PAO dielectric table."""

    if not data.rows:
        raise InputError("cannot plot empty PAO dielectric data")
    if component != "all" and component not in OPTICS_COMPONENTS:
        raise InputError(
            f"unsupported PAO dielectric component: {component!r}",
            hint="choose all, xx, yy, zz, xy, xz, or yz",
        )
    if part not in {*_PARTS, "both"}:
        raise InputError(
            f"unsupported PAO dielectric part: {part!r}",
            hint="choose real, imag, or both",
        )

    selected_parts = _PARTS if part == "both" else (part,)
    if component == "all":
        selected_components = _DIAGONAL_COMPONENTS if diagonal_only else OPTICS_COMPONENTS
    else:
        selected_components = (component,)
    output_path, image_format = resolve_image_path(output, "pao_eps.png")
    pyplot = import_pyplot(show=show)
    energies = [row.energy_ev for row in data.rows]
    part_labels = {
        "real": r"$\mathrm{Re}\,\varepsilon$",
        "imag": r"$\mathrm{Im}\,\varepsilon$",
    }

    def draw(axis: Any, component_name: str, current_part: str) -> None:
        index = OPTICS_COMPONENTS.index(component_name)
        values = [(row.eps1 if current_part == "real" else row.eps2)[index] for row in data.rows]
        color = _REAL_COLOR if current_part == "real" else _IMAG_COLOR
        axis.plot(
            energies,
            values,
            color=color,
            linewidth=1.35,
            label=part_labels[current_part],
        )
        if yscale == "linear":
            axis.fill_between(energies, 0.0, values, color=color, alpha=0.10)

    figure = _plot_component_panels(
        pyplot,
        selected_components,
        selected_parts,
        part_labels=part_labels,
        yscale=yscale,
        linthresh=linthresh,
        draw=draw,
    )
    return _finalize_figure(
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


def _plot_curves(
    data: Dataset,
    output: str | Path | None,
    x_name: str,
    series: Iterable[tuple[str, list[float]]],
    *,
    show: bool,
    force: bool,
    default_name: str,
    ylabel: str,
    title: str | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    plot_title: str | None = None,
) -> Path:
    x = _values(data, x_name)
    plotted = list(series)
    output_path, image_format = resolve_image_path(output, default_name)
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.4, 4.6))
    apply_palette(axis)
    axis.margins(x=0)
    for label, values in plotted:
        axis.plot(x, values, linewidth=1.35, label=label)
    axis.set_xlabel(_axis_label(x_name))
    axis.set_ylabel(_pretty_label(ylabel))
    if title:
        axis.set_title(title)
    if len(plotted) > 1:
        if len(plotted) > 6:
            axis.legend(
                fontsize=8,
                frameon=False,
                bbox_to_anchor=(1.02, 1.0),
                loc="upper left",
                borderaxespad=0.0,
            )
        else:
            axis.legend(fontsize=8.5, frameon=False)
    figure.tight_layout(pad=0.8)
    return _finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
        figsize=figsize,
        dpi=dpi,
        title=plot_title if plot_title is not None else title,
    )


def _plot_curve_columns(
    data: Dataset,
    output: str | Path | None,
    column: str,
    *,
    show: bool,
    force: bool,
    title: str | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    plot_title: str | None = None,
) -> Path:
    x_name = "energy_ev" if "energy_ev" in _column_names(data) else _column_names(data)[0]
    values = _values(data, column)
    return _plot_curves(
        data,
        output,
        x_name,
        ((column, values),),
        show=show,
        force=force,
        default_name=f"pao_{column}.png",
        ylabel=column,
        title=title,
        figsize=figsize,
        dpi=dpi,
        plot_title=plot_title,
    )


def _plot_pdos(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    names = _column_names(data)
    x_name = "energy_ev" if "energy_ev" in names else "energy_ha"
    series = [
        (_pdos_label(data, name), _values(data, name)) for name in names if name.startswith("pdos_")
    ]
    if not series:
        raise InputError("PAO PDOS table has no pdos_ columns")
    ylabel = "PDOS (states/eV)"
    if str(data.metadata.get("dos_unit", "")) not in {"", "states/eV"}:
        ylabel = f"PDOS ({data.metadata['dos_unit']})"
    return _plot_curves(
        data,
        output,
        x_name,
        series,
        show=show,
        force=force,
        default_name="pao_pdos.png",
        ylabel=ylabel,
        figsize=figsize,
        dpi=dpi,
        title=title,
    )


def _pdos_label(data: Dataset, column: str) -> str:
    channels = data.metadata.get("channels")
    if isinstance(channels, list):
        for channel in channels:
            if not isinstance(channel, Mapping):
                continue
            for key, value in channel.items():
                if key == "column" and str(value) == column:
                    label = channel.get("label")
                    if isinstance(label, str) and label:
                        return label
    return column


def _plot_sigma(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    component: str,
    part: str,
    yscale: str = "linear",
    linthresh: float | None = None,
    diagonal_only: bool = False,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    if component != "all" and component not in _TENSOR_COMPONENTS:
        raise InputError(
            f"unsupported PAO conductivity component: {component!r}",
            hint="choose all, xx, yy, zz, xy, xz, or yz",
        )
    if part not in {*_PARTS, "both"}:
        raise InputError(
            f"unsupported PAO conductivity part: {part!r}",
            hint="choose real, imag, or both",
        )
    selected_parts = _PARTS if part == "both" else (part,)
    if component == "all":
        selected_components = _DIAGONAL_COMPONENTS if diagonal_only else _TENSOR_COMPONENTS
    else:
        selected_components = (component,)
    output_path, image_format = resolve_image_path(output, "pao_sigma.png")
    pyplot = import_pyplot(show=show)
    energies = _values(data, "energy_ev")
    part_labels = {
        "real": r"$\mathrm{Re}\,\sigma$",
        "imag": r"$\mathrm{Im}\,\sigma$",
    }

    def draw(axis: Any, component_name: str, current_part: str) -> None:
        column = "sigma1" if current_part == "real" else "sigma2"
        values = _values(data, f"{column}_{component_name}")
        color = _REAL_COLOR if current_part == "real" else _IMAG_COLOR
        axis.plot(
            energies,
            values,
            color=color,
            linewidth=1.35,
            label=part_labels[current_part],
        )
        if yscale == "linear":
            axis.fill_between(energies, 0.0, values, color=color, alpha=0.10)

    figure = _plot_component_panels(
        pyplot,
        selected_components,
        selected_parts,
        part_labels=part_labels,
        yscale=yscale,
        linthresh=linthresh,
        draw=draw,
    )
    return _finalize_figure(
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


def _plot_derived(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    groups = (
        ("EELS", ("eels_x", "eels_y", "eels_z")),
        (r"Refractive index $n$", ("nref_x", "nref_y", "nref_z")),
        (r"Extinction coeff. $k$", ("kref_x", "kref_y", "kref_z")),
        (r"Absorption $\alpha$", ("alpha_x", "alpha_y", "alpha_z")),
        (r"Reflectivity $R$", ("refl_x", "refl_y", "refl_z")),
    )
    output_path, image_format = resolve_image_path(output, "pao_derived.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(
        3,
        2,
        sharex=True,
        squeeze=False,
        figsize=(9.6, 7.8),
    )
    energies = _values(data, "energy_ev")
    flat_axes = list(axes.ravel())
    for axis, (label, names) in zip(flat_axes[: len(groups)], groups, strict=True):
        apply_palette(axis)
        axis.margins(x=0)
        for name, component_label in zip(names, ("x", "y", "z"), strict=True):
            axis.plot(energies, _values(data, name), linewidth=1.3, label=component_label)
        axis.set_ylabel(label)
        axis.legend(fontsize=8.5, frameon=False)
    flat_axes[-1].set_visible(False)
    axes[1, 1].set_xlabel("Energy (eV)")
    axes[2, 0].set_xlabel("Energy (eV)")
    figure.tight_layout(pad=0.9, h_pad=0.9, w_pad=0.9)
    return _finalize_figure(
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


def _plot_emissivity(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    names = _column_names(data)
    directional = [name for name in names if name.startswith("emis_th")]
    hemispherical = [name for name in names if name.startswith("emish_")]
    output_path, image_format = resolve_image_path(output, "pao_emissivity.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, sharex=True, squeeze=False, figsize=(6.6, 7.2))
    apply_palette(axes[0, 0])
    apply_palette(axes[1, 0])
    axes[0, 0].margins(x=0)
    axes[1, 0].margins(x=0)
    energies = _values(data, "energy_ev")
    for name in directional:
        axes[0, 0].plot(energies, _values(data, name), linewidth=1.25, label=name)
    axes[0, 0].set_ylabel("Directional emissivity")
    if len(directional) > 6:
        axes[0, 0].legend(
            fontsize=7,
            frameon=False,
            bbox_to_anchor=(1.02, 1.0),
            loc="upper left",
            borderaxespad=0.0,
            ncol=1,
        )
    else:
        axes[0, 0].legend(fontsize=7, ncol=3, frameon=False)
    for name in hemispherical:
        axes[1, 0].plot(energies, _values(data, name), linewidth=1.25, label=name)
    axes[1, 0].set_ylabel("Hemispherical emissivity")
    axes[1, 0].set_xlabel("Energy (eV)")
    axes[1, 0].legend(fontsize=8, frameon=False)
    figure.tight_layout(pad=0.9, h_pad=0.9)
    return _finalize_figure(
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


def _plot_emist(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    row = data.rows[0]
    labels = ["x", "y", "z"]
    values = [
        _number(row[_column_index(data, f"emist_{label}")], f"emist_{label}") for label in labels
    ]
    temperature = row[_column_index(data, "temperature_k")]
    output_path, image_format = resolve_image_path(output, "pao_emist.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.0, 4.4))
    axis.bar(
        labels,
        values,
        width=0.55,
        color=SCIENTIFIC_PALETTE[0],
        edgecolor="#143452",
        linewidth=0.7,
    )
    axis.axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
    axis.set_xlabel("Direction")
    axis.set_ylabel("Total hemispherical emissivity")
    axis.set_title(f"T = {temperature} K")
    figure.tight_layout(pad=0.8)
    return _finalize_figure(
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
