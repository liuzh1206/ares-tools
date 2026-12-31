"""PAO transport and parameterized plots."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import (
    SCIENTIFIC_PALETTE,
    ZERO_LINE_COLOR,
    apply_palette,
    import_pyplot,
    resolve_image_path,
    select_colormap,
    style_colorbar,
)

from ._helpers import (
    _DIAGONAL_COMPONENTS,
    _TENSOR_COMPONENTS,
    _close,
    _column_index,
    _column_names,
    _finalize_figure,
    _number,
    _pretty_label,
    _values,
)

_GRID_DEFAULTS = {
    "sigma-dc": "sigma_xx",
    "hall": "r_h_trace",
    "nernst": "n_xxx",
    "mobility": "mobility_xx",
}
_GRID_CURVE_KINDS = frozenset(_GRID_DEFAULTS)


def plot_pao_parameterized(
    kind: str,
    series: list[tuple[str, Dataset]],
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    """Plot the parameterized conductivity or linear-response family."""

    if kind not in {"cond", "linresp"}:
        raise InputError(f"unsupported parameterized PAO plot kind: {kind!r}")
    if not series:
        raise InputError("cannot plot an empty parameterized PAO result set")
    value_column = "sigma" if kind == "cond" else "chi"
    output_path, image_format = resolve_image_path(output, f"pao_{kind}.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.4, 4.6))
    apply_palette(axis)
    axis.margins(x=0)
    for label, data in series:
        axis.plot(
            _values(data, "energy_ev"),
            _values(data, value_column),
            linewidth=1.35,
            label=label,
        )
    axis.set_xlabel("Energy (eV)")
    axis.set_ylabel(_pretty_label(value_column))
    if len(series) > 1:
        if len(series) > 6:
            axis.legend(
                fontsize=8,
                frameon=False,
                bbox_to_anchor=(1.02, 1.0),
                loc="upper left",
                borderaxespad=0.0,
            )
        else:
            axis.legend(fontsize=8.5, ncol=2, frameon=False)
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


def _plot_transport(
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
    sigma = [
        _number(row[_column_index(data, f"sigma_{c}")], f"sigma_{c}") for c in _TENSOR_COMPONENTS
    ]
    seebeck = [
        _number(row[_column_index(data, f"seebeck_{c}")], f"seebeck_{c}")
        for c in _TENSOR_COMPONENTS
    ]
    output_path, image_format = resolve_image_path(output, "pao_transport.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, squeeze=False, figsize=(6.4, 6.8))
    axes[0, 0].bar(
        list(_TENSOR_COMPONENTS),
        sigma,
        width=0.55,
        color=SCIENTIFIC_PALETTE[0],
        edgecolor="#143452",
        linewidth=0.7,
    )
    axes[0, 0].axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
    axes[0, 0].set_ylabel(r"$\sigma$ (S/m)")
    axes[1, 0].bar(
        list(_TENSOR_COMPONENTS),
        seebeck,
        width=0.55,
        color=SCIENTIFIC_PALETTE[0],
        edgecolor="#143452",
        linewidth=0.7,
    )
    axes[1, 0].axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
    axes[1, 0].set_ylabel("Seebeck (V/K)")
    axes[1, 0].set_xlabel("Tensor component")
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


def _plot_grid(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    default_column: str,
    column: str | None,
    temperature: float | None,
    mu: float | None,
    kind: str,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    names = _column_names(data)
    selected = column or default_column
    if selected not in names:
        raise InputError(
            f"PAO {kind} table has no column {selected!r}",
            hint="available columns: " + ", ".join(names),
        )
    mu_column = "mu_ev" if "mu_ev" in names else "mu_ha"
    mu_label = r"$\mu$ (eV)" if mu_column == "mu_ev" else r"$\mu$ (Ha)"
    temperatures = _values(data, "temperature_k")
    mus = _values(data, mu_column)
    values = _values(data, selected)

    if temperature is not None or mu is not None:
        selected_indices = [
            index
            for index, (t_value, mu_value) in enumerate(zip(temperatures, mus, strict=True))
            if (temperature is None or _close(t_value, temperature))
            and (mu is None or _close(mu_value, mu))
        ]
        if not selected_indices:
            raise InputError(
                "no PAO grid rows match the requested temperature/mu slice",
                hint="use values present in the table's temperature_k and mu columns",
            )
        output_path, image_format = resolve_image_path(output, f"pao_{kind}.png")
        pyplot = import_pyplot(show=show)
        figure, axis = pyplot.subplots(figsize=(6.4, 4.6))
        apply_palette(axis)
        if temperature is not None and mu is not None:
            axis.bar(
                [selected],
                [values[selected_indices[0]]],
                width=0.55,
                color=SCIENTIFIC_PALETTE[0],
                edgecolor="#143452",
                linewidth=0.7,
            )
            axis.axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
            axis.set_ylabel(_pretty_label(selected))
        elif temperature is not None:
            xs = [mus[index] for index in selected_indices]
            ys = [values[index] for index in selected_indices]
            order = sorted(range(len(xs)), key=xs.__getitem__)
            axis.plot(
                [xs[i] for i in order],
                [ys[i] for i in order],
                color=SCIENTIFIC_PALETTE[0],
                linewidth=1.35,
                marker="o",
                markersize=4.5,
            )
            axis.margins(x=0)
            axis.set_xlabel(mu_label)
            axis.set_ylabel(_pretty_label(selected))
        else:
            xs = [temperatures[index] for index in selected_indices]
            ys = [values[index] for index in selected_indices]
            order = sorted(range(len(xs)), key=xs.__getitem__)
            axis.plot(
                [xs[i] for i in order],
                [ys[i] for i in order],
                color=SCIENTIFIC_PALETTE[0],
                linewidth=1.35,
                marker="o",
                markersize=4.5,
            )
            axis.margins(x=0)
            axis.set_xlabel("Temperature (K)")
            axis.set_ylabel(_pretty_label(selected))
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

    unique_temperatures = sorted(set(temperatures))
    unique_mus = sorted(set(mus))
    output_path, image_format = resolve_image_path(output, f"pao_{kind}.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.4, 4.8))
    apply_palette(axis)
    cmap, vmin, vmax = select_colormap(values)
    cmap_kwargs: dict[str, Any] = {"cmap": cmap}
    if vmin is not None and vmax is not None:
        cmap_kwargs["vmin"] = vmin
        cmap_kwargs["vmax"] = vmax
    if len(unique_temperatures) < 2 or len(unique_mus) < 2:
        scatter = axis.scatter(temperatures, mus, c=values, **cmap_kwargs)
        axis.set_xlabel("Temperature (K)")
        axis.set_ylabel(mu_label)
    else:
        t_index = {value: index for index, value in enumerate(unique_temperatures)}
        mu_index = {value: index for index, value in enumerate(unique_mus)}
        matrix = [[math.nan for _ in unique_temperatures] for _ in unique_mus]
        for t_value, mu_value, value in zip(temperatures, mus, values, strict=True):
            matrix[mu_index[mu_value]][t_index[t_value]] = value
        scatter = axis.pcolormesh(
            unique_temperatures,
            unique_mus,
            matrix,
            shading="nearest",
            **cmap_kwargs,
        )
        axis.set_xlabel("Temperature (K)")
        axis.set_ylabel(mu_label)
    colorbar = figure.colorbar(scatter, ax=axis, label=_pretty_label(selected))
    style_colorbar(colorbar)
    figure.tight_layout(pad=0.9)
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


# Keep _DIAGONAL_COMPONENTS referenced for potential transport-only diagonal filtering exports.
_ = _DIAGONAL_COMPONENTS
