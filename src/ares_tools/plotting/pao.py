"""PAO text-result plots, dispatched by result kind.

ARES-PAO tables are long, schema-tagged text results.  This module owns the
PAO-specific plot choices; ``plotting.optics`` keeps the native ARES optics
plot.  Plotting consumes already parsed data and never recomputes scientific
quantities.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import finalize_figure, import_pyplot, resolve_image_path
from ares_tools.plotting.bands import plot_bands
from ares_tools.plotting.dos import plot_dos
from ares_tools.plotting.optics import (
    _IMAG_COLOR,
    _REAL_COLOR,
    _plot_component_panels,
)
from ares_tools.results.optics import OPTICS_COMPONENTS
from ares_tools.results.pao import PaoEpsData

__all__ = [
    "plot_pao_bands",
    "plot_pao_dos",
    "plot_pao_eps",
    "plot_pao_parameterized",
    "plot_pao_table",
]

_PARTS = ("real", "imag")
_TENSOR_COMPONENTS = ("xx", "yy", "zz", "xy", "xz", "yz")
_GRID_DEFAULTS = {
    "sigma-dc": "sigma_xx",
    "hall": "r_h_trace",
    "nernst": "n_xxx",
    "mobility": "mobility_xx",
}
_GRID_CURVE_KINDS = frozenset(_GRID_DEFAULTS)


def plot_pao_bands(
    data: Any,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot a PAO band or eigenvalue table through the PAO plot entry point."""

    return plot_bands(data, output, show=show, force=force)


def plot_pao_dos(
    data: Any,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot a PAO DOS table through the PAO plot entry point."""

    return plot_dos(data, output, show=show, force=force)


def plot_pao_eps(
    data: PaoEpsData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    component: str = "all",
    part: str = "both",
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
    selected_components = OPTICS_COMPONENTS if component == "all" else (component,)
    output_path, image_format = resolve_image_path(output, "pao_eps.png")
    pyplot = import_pyplot(show=show)
    energies = [row.energy_ev for row in data.rows]

    both = len(selected_parts) > 1

    def draw(axis: Any, component_name: str) -> None:
        index = OPTICS_COMPONENTS.index(component_name)
        if "real" in selected_parts:
            axis.plot(
                energies,
                [row.eps1[index] for row in data.rows],
                color=_REAL_COLOR,
                linewidth=1.2,
                label="Re ε",
            )
        if "imag" in selected_parts:
            axis.plot(
                energies,
                [row.eps2[index] for row in data.rows],
                color=_IMAG_COLOR,
                linewidth=1.2,
                label="Im ε",
            )
        if both and component_name == selected_components[0]:
            axis.legend(fontsize=8)

    ylabel = "ε" if both else ("Re ε" if selected_parts[0] == "real" else "Im ε")
    figure = _plot_component_panels(
        pyplot,
        selected_components,
        ylabel=ylabel,
        draw=draw,
    )
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def plot_pao_table(
    kind: str,
    data: Dataset,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    component: str = "all",
    part: str = "both",
    column: str | None = None,
    temperature: float | None = None,
    mu: float | None = None,
) -> Path:
    """Plot one generic PAO result table using its kind-specific layout."""

    if not data.rows:
        raise InputError("cannot plot empty PAO result data")
    if kind == "pdos":
        return _plot_pdos(data, output, show=show, force=force)
    if kind == "sigma":
        return _plot_sigma(
            data,
            output,
            show=show,
            force=force,
            component=component,
            part=part,
        )
    if kind == "derived":
        return _plot_derived(data, output, show=show, force=force)
    if kind == "jdos":
        return _plot_curve_columns(data, output, "jdos_total", show=show, force=force)
    if kind == "emissivity":
        return _plot_emissivity(data, output, show=show, force=force)
    if kind == "emist":
        return _plot_emist(data, output, show=show, force=force)
    if kind == "transport":
        return _plot_transport(data, output, show=show, force=force)
    if kind in _GRID_CURVE_KINDS:
        return _plot_grid(
            data,
            output,
            show=show,
            force=force,
            default_column=_GRID_DEFAULTS[kind],
            column=column,
            temperature=temperature,
            mu=mu,
            kind=kind,
        )
    if kind == "pbands":
        return _plot_pbands(data, output, show=show, force=force)
    if kind == "bocc":
        return _plot_bocc(data, output, show=show, force=force)
    if kind == "berry":
        return _plot_berry(data, output, show=show, force=force)
    if kind == "chern":
        return _plot_chern(data, output, show=show, force=force)
    if kind == "wilson":
        return _plot_wilson(data, output, show=show, force=force)
    if kind == "weyl":
        return _plot_weyl(data, output, show=show, force=force)
    if kind == "hall-ac":
        return _plot_hall_ac(data, output, show=show, force=force)
    if kind == "polarization":
        return _plot_polarization(data, output, show=show, force=force)
    if kind == "cond":
        return _plot_curve_columns(data, output, "sigma", show=show, force=force)
    if kind == "linresp":
        return _plot_curve_columns(
            data,
            output,
            "chi",
            show=show,
            force=force,
            title=_linresp_title(data),
        )
    raise InputError(
        f"cannot plot PAO result kind {kind!r}",
        hint="expected a supported PAO result table",
    )


def plot_pao_parameterized(
    kind: str,
    series: list[tuple[str, Dataset]],
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
) -> Path:
    """Plot the parameterized conductivity or linear-response family."""

    if kind not in {"cond", "linresp"}:
        raise InputError(f"unsupported parameterized PAO plot kind: {kind!r}")
    if not series:
        raise InputError("cannot plot an empty parameterized PAO result set")
    value_column = "sigma" if kind == "cond" else "chi"
    output_path, image_format = resolve_image_path(output, f"pao_{kind}.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(7.5, 5.0))
    for label, data in series:
        axis.plot(
            _values(data, "energy_ev"),
            _values(data, value_column),
            linewidth=1.0,
            label=label,
        )
    axis.set_xlabel("Energy (eV)")
    axis.set_ylabel(value_column)
    if len(series) > 1:
        axis.legend(fontsize=7, ncol=2)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _column_names(data: Dataset) -> list[str]:
    return [column.name for column in data.columns]


def _column_index(data: Dataset, name: str) -> int:
    for index, column in enumerate(data.columns):
        if column.name == name:
            return index
    raise InputError(
        f"PAO table has no column {name!r}",
        hint="available columns: " + ", ".join(_column_names(data)),
    )


def _values(data: Dataset, name: str) -> list[float]:
    index = _column_index(data, name)
    return [_number(row[index], name) for row in data.rows]


def _number(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"PAO column {name!r} is not numeric")
    return float(value)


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
) -> Path:
    x = _values(data, x_name)
    plotted = list(series)
    output_path, image_format = resolve_image_path(output, default_name)
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    for label, values in plotted:
        axis.plot(x, values, linewidth=1.0, label=label)
    axis.set_xlabel(_axis_label(x_name))
    axis.set_ylabel(ylabel)
    if title:
        axis.set_title(title)
    if len(plotted) > 1:
        axis.legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_curve_columns(
    data: Dataset,
    output: str | Path | None,
    column: str,
    *,
    show: bool,
    force: bool,
    title: str | None = None,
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
    )


def _plot_pdos(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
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
    selected_components = _TENSOR_COMPONENTS if component == "all" else (component,)
    output_path, image_format = resolve_image_path(output, "pao_sigma.png")
    pyplot = import_pyplot(show=show)
    energies = _values(data, "energy_ev")

    both = len(selected_parts) > 1

    def draw(axis: Any, component_name: str) -> None:
        if "real" in selected_parts:
            axis.plot(
                energies,
                _values(data, f"sigma1_{component_name}"),
                color=_REAL_COLOR,
                linewidth=1.2,
                label="Re σ",
            )
        if "imag" in selected_parts:
            axis.plot(
                energies,
                _values(data, f"sigma2_{component_name}"),
                color=_IMAG_COLOR,
                linewidth=1.2,
                label="Im σ",
            )
        if both and component_name == selected_components[0]:
            axis.legend(fontsize=8)

    ylabel = "σ" if both else ("Re σ" if selected_parts[0] == "real" else "Im σ")
    figure = _plot_component_panels(
        pyplot,
        selected_components,
        ylabel=ylabel,
        draw=draw,
    )
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_derived(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    groups = (
        ("EELS", ("eels_x", "eels_y", "eels_z")),
        ("n_ref", ("nref_x", "nref_y", "nref_z")),
        ("k_ref", ("kref_x", "kref_y", "kref_z")),
        ("absorption", ("alpha_x", "alpha_y", "alpha_z")),
        ("reflection", ("refl_x", "refl_y", "refl_z")),
    )
    output_path, image_format = resolve_image_path(output, "pao_derived.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(
        len(groups),
        1,
        sharex=True,
        squeeze=False,
        figsize=(6.4, 2.5 * len(groups)),
    )
    energies = _values(data, "energy_ev")
    for axis, (label, names) in zip(axes[:, 0], groups, strict=True):
        for name in names:
            axis.plot(energies, _values(data, name), linewidth=1.0, label=name)
        axis.set_ylabel(label)
        axis.legend(fontsize=8)
    axes[-1, 0].set_xlabel("Energy (eV)")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_emissivity(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    names = _column_names(data)
    directional = [name for name in names if name.startswith("emis_th")]
    hemispherical = [name for name in names if name.startswith("emish_")]
    output_path, image_format = resolve_image_path(output, "pao_emissivity.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, sharex=True, squeeze=False, figsize=(6.4, 8.4))
    energies = _values(data, "energy_ev")
    for name in directional:
        axes[0, 0].plot(energies, _values(data, name), linewidth=1.0, label=name)
    axes[0, 0].set_ylabel("Directional emissivity")
    axes[0, 0].legend(fontsize=7, ncol=3)
    for name in hemispherical:
        axes[1, 0].plot(energies, _values(data, name), linewidth=1.0, label=name)
    axes[1, 0].set_ylabel("Hemispherical emissivity")
    axes[1, 0].set_xlabel("Energy (eV)")
    axes[1, 0].legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_emist(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    row = data.rows[0]
    labels = ["x", "y", "z"]
    values = [
        _number(row[_column_index(data, f"emist_{label}")], f"emist_{label}") for label in labels
    ]
    temperature = row[_column_index(data, "temperature_k")]
    output_path, image_format = resolve_image_path(output, "pao_emist.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    axis.bar(labels, values)
    axis.set_xlabel("Direction")
    axis.set_ylabel("Total hemispherical emissivity")
    axis.set_title(f"T = {temperature} K")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_transport(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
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
    figure, axes = pyplot.subplots(2, 1, squeeze=False, figsize=(6.4, 7.0))
    axes[0, 0].bar(list(_TENSOR_COMPONENTS), sigma)
    axes[0, 0].set_ylabel("σ (S/m)")
    axes[1, 0].bar(list(_TENSOR_COMPONENTS), seebeck)
    axes[1, 0].set_ylabel("Seebeck (V/K)")
    axes[1, 0].set_xlabel("Tensor component")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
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
) -> Path:
    names = _column_names(data)
    selected = column or default_column
    if selected not in names:
        raise InputError(
            f"PAO {kind} table has no column {selected!r}",
            hint="available columns: " + ", ".join(names),
        )
    mu_column = "mu_ev" if "mu_ev" in names else "mu_ha"
    mu_label = "Mu (eV)" if mu_column == "mu_ev" else "Mu (Ha)"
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
        figure, axis = pyplot.subplots()
        if temperature is not None and mu is not None:
            axis.bar([selected], [values[selected_indices[0]]])
            axis.set_ylabel(selected)
        elif temperature is not None:
            xs = [mus[index] for index in selected_indices]
            ys = [values[index] for index in selected_indices]
            order = sorted(range(len(xs)), key=xs.__getitem__)
            axis.plot([xs[i] for i in order], [ys[i] for i in order], marker="o")
            axis.set_xlabel(mu_label)
            axis.set_ylabel(selected)
        else:
            xs = [temperatures[index] for index in selected_indices]
            ys = [values[index] for index in selected_indices]
            order = sorted(range(len(xs)), key=xs.__getitem__)
            axis.plot([xs[i] for i in order], [ys[i] for i in order], marker="o")
            axis.set_xlabel("Temperature (K)")
            axis.set_ylabel(selected)
        figure.tight_layout()
        return finalize_figure(
            pyplot,
            figure,
            output=output_path,
            image_format=image_format,
            show=show,
            force=force,
        )

    unique_temperatures = sorted(set(temperatures))
    unique_mus = sorted(set(mus))
    output_path, image_format = resolve_image_path(output, f"pao_{kind}.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    if len(unique_temperatures) < 2 or len(unique_mus) < 2:
        scatter = axis.scatter(temperatures, mus, c=values, cmap="viridis")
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
            cmap="viridis",
        )
        axis.set_xlabel("Temperature (K)")
        axis.set_ylabel(mu_label)
    figure.colorbar(scatter, ax=axis, label=selected)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_pbands(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    x_name = "path_coordinate" if "path_coordinate" in _column_names(data) else "k_index"
    x = _values(data, x_name)
    energies = _values(data, "energy_ev")
    weights = _values(data, "weight")
    spins = _values(data, "spin")
    max_weight = max((abs(value) for value in weights), default=0.0)
    sizes = [3.0 + (500.0 * abs(value) / max_weight if max_weight else 0.0) for value in weights]
    output_path, image_format = resolve_image_path(output, "pao_pbands.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    for spin, label, color in ((1.0, "spin 1", "#1f77b4"), (2.0, "spin 2", "#d62728")):
        indices = [index for index, value in enumerate(spins) if _close(value, spin)]
        if indices:
            axis.scatter(
                [x[index] for index in indices],
                [energies[index] for index in indices],
                s=[sizes[index] for index in indices],
                alpha=0.5,
                label=label,
                color=color,
                edgecolors="none",
            )
    axis.set_xlabel("K path coordinate")
    axis.set_ylabel("Energy (eV)")
    if any(spin in {1.0, 2.0} for spin in spins):
        axis.legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_bocc(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    bands = _values(data, "band_index")
    atoms = _values(data, "atom")
    ls = _values(data, "l")
    spins = _values(data, "spin")
    fractions = _values(data, "fraction")
    band_occupations = _values(data, "band_occupation_electrons")
    unique_bands = sorted(set(bands))
    orbitals = sorted(
        {(int(atom), int(ell), int(spin)) for atom, ell, spin in zip(atoms, ls, spins, strict=True)}
    )
    band_index = {value: index for index, value in enumerate(unique_bands)}
    orbital_index = {value: index for index, value in enumerate(orbitals)}
    matrix = [[math.nan for _ in unique_bands] for _ in orbitals]
    for band, atom, ell, spin, fraction in zip(bands, atoms, ls, spins, fractions, strict=True):
        matrix[orbital_index[(int(atom), int(ell), int(spin))]][band_index[band]] = fraction
    occupation_by_band = {}
    for band, occupation in zip(bands, band_occupations, strict=True):
        occupation_by_band.setdefault(band, occupation)
    output_path, image_format = resolve_image_path(output, "pao_bocc.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, sharex=False, squeeze=False, figsize=(6.4, 8.0))
    axes[0, 0].plot(
        unique_bands,
        [occupation_by_band[band] for band in unique_bands],
        marker="o",
    )
    axes[0, 0].set_ylabel("Band occupation (electrons)")
    axes[0, 0].set_xlabel("Band index")
    image = axes[1, 0].imshow(
        matrix,
        aspect="auto",
        origin="lower",
        interpolation="nearest",
    )
    axes[1, 0].set_xlabel("Band index")
    axes[1, 0].set_ylabel("Orbital (atom, l, spin)")
    axes[1, 0].set_xticks(range(len(unique_bands)), [str(int(value)) for value in unique_bands])
    axes[1, 0].set_yticks(
        range(len(orbitals)),
        [f"atom {atom}, l={ell}, spin {spin}" for atom, ell, spin in orbitals],
    )
    figure.colorbar(image, ax=axes[1, 0], label="Orbital fraction")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_berry(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    x = _values(data, "kx")
    y = _values(data, "ky")
    values = _values(data, "omega_angstrom2")
    output_path, image_format = resolve_image_path(output, "pao_berry.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    scatter = axis.scatter(x, y, c=values, cmap="viridis")
    axis.set_xlabel("kx")
    axis.set_ylabel("ky")
    figure.colorbar(scatter, ax=axis, label="Berry curvature (Å²)")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_chern(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    k1 = _values(data, "k1")
    k2 = _values(data, "k2")
    values = _values(data, "omega_angstrom2")
    unique_k1 = sorted(set(k1))
    unique_k2 = sorted(set(k2))
    matrix = [[math.nan for _ in unique_k1] for _ in unique_k2]
    k1_index = {value: index for index, value in enumerate(unique_k1)}
    k2_index = {value: index for index, value in enumerate(unique_k2)}
    for x, y, value in zip(k1, k2, values, strict=True):
        matrix[k2_index[y]][k1_index[x]] = value
    output_path, image_format = resolve_image_path(output, "pao_chern.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    image = axis.pcolormesh(unique_k1, unique_k2, matrix, shading="nearest", cmap="viridis")
    axis.set_xlabel("k1")
    axis.set_ylabel("k2")
    figure.colorbar(image, ax=axis, label="Chern curvature (Å²)")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_wilson(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    k2 = _values(data, "k2")
    wcc = _values(data, "wcc")
    branches = _values(data, "branch")
    spins = _values(data, "spin")
    output_path, image_format = resolve_image_path(output, "pao_wilson.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots()
    groups: dict[tuple[int, int], list[int]] = {}
    for index, (branch, spin) in enumerate(zip(branches, spins, strict=True)):
        groups.setdefault((int(branch), int(spin)), []).append(index)
    for (branch, spin), indices in sorted(groups.items()):
        ordered = sorted(indices, key=lambda index: k2[index])
        axis.plot(
            [k2[index] for index in ordered],
            [wcc[index] for index in ordered],
            marker="o",
            linewidth=1.0,
            label=f"branch {branch}, spin {spin}",
        )
    axis.set_xlabel("k2")
    axis.set_ylabel("Wilson loop WCC")
    if len(groups) > 1:
        axis.legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_weyl(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    output_path, image_format = resolve_image_path(output, "pao_weyl.png")
    pyplot = import_pyplot(show=show)
    figure = pyplot.figure()
    axis = figure.add_subplot(111, projection="3d")
    scatter = axis.scatter(
        _values(data, "kx_cart"),
        _values(data, "ky_cart"),
        _values(data, "kz_cart"),
        c=_values(data, "chirality"),
        cmap="coolwarm",
    )
    axis.set_xlabel("kx (1/Å)")
    axis.set_ylabel("ky (1/Å)")
    axis.set_zlabel("kz (1/Å)")
    figure.colorbar(scatter, ax=axis, label="Chirality")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_hall_ac(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    names = _column_names(data)
    has_spin = "spol" in names
    energies = _values(data, "energy_ev")
    ipol = _values(data, "ipol")
    jpol = _values(data, "jpol")
    spol = _values(data, "spol") if has_spin else [0.0] * len(ipol)
    sigma_re = _values(data, "sigma_re")
    sigma_im = _values(data, "sigma_im")
    groups: dict[tuple[int, int, int], list[int]] = {}
    for index, (i, j, s) in enumerate(zip(ipol, jpol, spol, strict=True)):
        groups.setdefault((int(i), int(j), int(s)), []).append(index)
    output_path, image_format = resolve_image_path(output, "pao_hall_ac.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, sharex=True, squeeze=False, figsize=(6.4, 7.0))
    for (i, j, s), indices in sorted(groups.items()):
        ordered = sorted(indices, key=lambda index: energies[index])
        label = f"{i}{j}" + (f" spin {s}" if has_spin else "")
        axes[0, 0].plot(
            [energies[index] for index in ordered],
            [sigma_re[index] for index in ordered],
            linewidth=1.0,
            label=label,
        )
        axes[1, 0].plot(
            [energies[index] for index in ordered],
            [sigma_im[index] for index in ordered],
            linewidth=1.0,
            label=label,
        )
    axes[0, 0].set_ylabel("Re σ")
    axes[1, 0].set_ylabel("Im σ")
    axes[1, 0].set_xlabel("Energy (eV)")
    if len(groups) > 1:
        axes[0, 0].legend(fontsize=8)
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _plot_polarization(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
) -> Path:
    directions = [str(row[_column_index(data, "direction")]) for row in data.rows]
    phases = _values(data, "phase_rad")
    polarizations = _values(data, "electronic_polarization_c_per_m2")
    output_path, image_format = resolve_image_path(output, "pao_polarization.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, squeeze=False, figsize=(6.4, 7.0))
    axes[0, 0].bar(directions, polarizations)
    axes[0, 0].set_ylabel("Electronic polarization (C/m²)")
    axes[1, 0].bar(directions, phases)
    axes[1, 0].set_ylabel("Phase (rad)")
    axes[1, 0].set_xlabel("Direction")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )


def _linresp_title(data: Dataset) -> str | None:
    label = data.metadata.get("label")
    kind = data.metadata.get("kind")
    if isinstance(label, str) and label:
        return f"Linear response: {label}" + (f" ({kind})" if isinstance(kind, str) else "")
    return None


def _axis_label(name: str) -> str:
    if name == "energy_ev":
        return "Energy (eV)"
    if name == "energy_ha":
        return "Energy (Ha)"
    return name


def _close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-6, abs_tol=1e-9)
