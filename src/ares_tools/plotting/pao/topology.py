"""PAO projected-band and topological plots."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import (
    BAND_SPIN2_COLOR,
    SCIENTIFIC_PALETTE,
    ZERO_LINE_COLOR,
    apply_palette,
    import_pyplot,
    resolve_image_path,
    select_colormap,
    style_colorbar,
)

from ._helpers import (
    _close,
    _column_index,
    _column_names,
    _finalize_figure,
    _values,
)


def _plot_pbands(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    x_name = "path_coordinate" if "path_coordinate" in _column_names(data) else "k_index"
    x = _values(data, x_name)
    energies = _values(data, "energy_ev")
    weights = _values(data, "weight")
    spins = _values(data, "spin")
    max_weight = max((abs(value) for value in weights), default=0.0)
    sizes = [4.0 + (180.0 * abs(value) / max_weight if max_weight else 0.0) for value in weights]
    output_path, image_format = resolve_image_path(output, "pao_pbands.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.2, 4.8))
    apply_palette(axis)
    axis.margins(x=0)
    for spin, label, color in (
        (1.0, "spin 1", SCIENTIFIC_PALETTE[0]),
        (2.0, "spin 2", BAND_SPIN2_COLOR),
    ):
        indices = [index for index, value in enumerate(spins) if _close(value, spin)]
        if indices:
            axis.scatter(
                [x[index] for index in indices],
                [energies[index] for index in indices],
                s=[sizes[index] for index in indices],
                alpha=0.65,
                label=label,
                color=color,
                edgecolors="none",
            )
    axis.set_xlabel("K path coordinate")
    axis.set_ylabel("Energy (eV)")
    if any(spin in {1.0, 2.0} for spin in spins):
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
        title=title,
    )


def _plot_bocc(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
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
    figure, axes = pyplot.subplots(2, 1, sharex=False, squeeze=False, figsize=(6.6, 7.2))
    apply_palette(axes[0, 0])
    axes[0, 0].margins(x=0)
    axes[0, 0].plot(
        unique_bands,
        [occupation_by_band[band] for band in unique_bands],
        color=SCIENTIFIC_PALETTE[0],
        linewidth=1.3,
        marker="o",
        markersize=4.5,
    )
    axes[0, 0].set_ylabel("Band occupation (electrons)")
    axes[0, 0].set_xlabel("Band index")
    image = axes[1, 0].imshow(
        matrix,
        aspect="auto",
        origin="lower",
        interpolation="nearest",
        vmin=0.0,
    )
    axes[1, 0].set_xlabel("Band index")
    axes[1, 0].set_ylabel("Orbital (atom, l, spin)")
    axes[1, 0].set_xticks(range(len(unique_bands)), [str(int(value)) for value in unique_bands])
    axes[1, 0].set_yticks(
        range(len(orbitals)),
        [f"atom {atom}, l={ell}, spin {spin}" for atom, ell, spin in orbitals],
    )
    colorbar = figure.colorbar(image, ax=axes[1, 0], label="Orbital fraction")
    style_colorbar(colorbar)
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


def _plot_berry(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    x = _values(data, "kx")
    y = _values(data, "ky")
    values = _values(data, "omega_angstrom2")
    output_path, image_format = resolve_image_path(output, "pao_berry.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.2, 4.8))
    apply_palette(axis)
    cmap, vmin, vmax = select_colormap(values)
    cmap_kwargs: dict[str, Any] = {"cmap": cmap}
    if vmin is not None and vmax is not None:
        cmap_kwargs["vmin"] = vmin
        cmap_kwargs["vmax"] = vmax
    scatter = axis.scatter(x, y, c=values, **cmap_kwargs)
    axis.set_xlabel(r"$k_x$")
    axis.set_ylabel(r"$k_y$")
    colorbar = figure.colorbar(scatter, ax=axis, label=r"Berry curvature ($\mathrm{\AA}^2$)")
    style_colorbar(colorbar)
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


def _plot_chern(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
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
    figure, axis = pyplot.subplots(figsize=(6.2, 4.8))
    apply_palette(axis)
    cmap, vmin, vmax = select_colormap(values)
    cmap_kwargs: dict[str, Any] = {"cmap": cmap}
    if vmin is not None and vmax is not None:
        cmap_kwargs["vmin"] = vmin
        cmap_kwargs["vmax"] = vmax
    image = axis.pcolormesh(
        unique_k1,
        unique_k2,
        matrix,
        shading="nearest",
        **cmap_kwargs,
    )
    axis.set_xlabel(r"$k_1$")
    axis.set_ylabel(r"$k_2$")
    colorbar = figure.colorbar(image, ax=axis, label=r"Chern curvature ($\mathrm{\AA}^2$)")
    style_colorbar(colorbar)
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


def _plot_wilson(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    k2 = _values(data, "k2")
    wcc = _values(data, "wcc")
    branches = _values(data, "branch")
    spins = _values(data, "spin")
    output_path, image_format = resolve_image_path(output, "pao_wilson.png")
    pyplot = import_pyplot(show=show)
    figure, axis = pyplot.subplots(figsize=(6.4, 4.6))
    apply_palette(axis)
    axis.margins(x=0)
    groups: dict[tuple[int, int], list[int]] = {}
    for index, (branch, spin) in enumerate(zip(branches, spins, strict=True)):
        groups.setdefault((int(branch), int(spin)), []).append(index)
    for (branch, spin), indices in sorted(groups.items()):
        ordered = sorted(indices, key=lambda index: k2[index])
        axis.plot(
            [k2[index] for index in ordered],
            [wcc[index] for index in ordered],
            marker="o",
            markersize=3.5,
            linewidth=1.25,
            label=f"branch {branch}, spin {spin}",
        )
    axis.set_xlabel(r"$k_2$")
    axis.set_ylabel("Wilson loop WCC")
    if len(groups) > 1:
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
        title=title,
    )


def _plot_weyl(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    output_path, image_format = resolve_image_path(output, "pao_weyl.png")
    pyplot = import_pyplot(show=show)
    figure = pyplot.figure(figsize=(6.4, 5.2))
    axis = figure.add_subplot(111, projection="3d")
    scatter = axis.scatter(
        _values(data, "kx_cart"),
        _values(data, "ky_cart"),
        _values(data, "kz_cart"),
        c=_values(data, "chirality"),
        cmap="coolwarm",
    )
    axis.set_xlabel(r"$k_x$ ($\mathrm{\AA}^{-1}$)")
    axis.set_ylabel(r"$k_y$ ($\mathrm{\AA}^{-1}$)")
    axis.set_zlabel(r"$k_z$ ($\mathrm{\AA}^{-1}$)")
    colorbar = figure.colorbar(scatter, ax=axis, label="Chirality")
    style_colorbar(colorbar)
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


def _plot_hall_ac(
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
    figure, axes = pyplot.subplots(2, 1, sharex=True, squeeze=False, figsize=(6.4, 6.8))
    apply_palette(axes[0, 0])
    apply_palette(axes[1, 0])
    axes[0, 0].margins(x=0)
    axes[1, 0].margins(x=0)
    for (i, j, s), indices in sorted(groups.items()):
        ordered = sorted(indices, key=lambda index: energies[index])
        label = f"{i}{j}" + (f" spin {s}" if has_spin else "")
        axes[0, 0].plot(
            [energies[index] for index in ordered],
            [sigma_re[index] for index in ordered],
            linewidth=1.25,
            label=label,
        )
        axes[1, 0].plot(
            [energies[index] for index in ordered],
            [sigma_im[index] for index in ordered],
            linewidth=1.25,
            label=label,
        )
    axes[0, 0].set_ylabel(r"$\mathrm{Re}\,\sigma$")
    axes[1, 0].set_ylabel(r"$\mathrm{Im}\,\sigma$")
    axes[1, 0].set_xlabel("Energy (eV)")
    if len(groups) > 1:
        axes[0, 0].legend(fontsize=8.5, frameon=False)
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


def _plot_polarization(
    data: Dataset,
    output: str | Path | None,
    *,
    show: bool,
    force: bool,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    directions = [str(row[_column_index(data, "direction")]) for row in data.rows]
    phases = _values(data, "phase_rad")
    polarizations = _values(data, "electronic_polarization_c_per_m2")
    output_path, image_format = resolve_image_path(output, "pao_polarization.png")
    pyplot = import_pyplot(show=show)
    figure, axes = pyplot.subplots(2, 1, squeeze=False, figsize=(6.4, 6.8))
    axes[0, 0].bar(
        directions,
        polarizations,
        width=0.55,
        color=SCIENTIFIC_PALETTE[0],
        edgecolor="#143452",
        linewidth=0.7,
    )
    axes[0, 0].axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
    axes[0, 0].set_ylabel("Electronic polarization (C/m²)")
    axes[1, 0].bar(
        directions,
        phases,
        width=0.55,
        color=SCIENTIFIC_PALETTE[0],
        edgecolor="#143452",
        linewidth=0.7,
    )
    axes[1, 0].axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.7, zorder=0)
    axes[1, 0].set_ylabel("Phase (rad)")
    axes[1, 0].set_xlabel("Direction")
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
