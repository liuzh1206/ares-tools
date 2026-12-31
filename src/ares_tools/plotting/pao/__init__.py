"""PAO text-result plots, dispatched by result kind."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import finalize_figure
from ares_tools.plotting.bands import plot_bands
from ares_tools.plotting.dos import plot_dos

from ._helpers import _linresp_title
from .optical import (
    _plot_curve_columns,
    _plot_derived,
    _plot_emissivity,
    _plot_emist,
    _plot_pdos,
    _plot_sigma,
    plot_pao_eps,
)
from .topology import (
    _plot_berry,
    _plot_bocc,
    _plot_chern,
    _plot_hall_ac,
    _plot_pbands,
    _plot_polarization,
    _plot_weyl,
    _plot_wilson,
)
from .transport import (
    _GRID_CURVE_KINDS,
    _GRID_DEFAULTS,
    _plot_grid,
    _plot_transport,
    plot_pao_parameterized,
)

__all__ = [
    "finalize_figure",
    "plot_pao_bands",
    "plot_pao_dos",
    "plot_pao_eps",
    "plot_pao_parameterized",
    "plot_pao_table",
]


def plot_pao_bands(
    data: Any,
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
    """Plot a PAO band or eigenvalue table through the PAO plot entry point."""

    return plot_bands(
        data,
        output,
        show=show,
        force=force,
        energy_min=energy_min,
        energy_max=energy_max,
        fermi_energy_ha=fermi_energy_ha,
        figsize=figsize,
        dpi=dpi,
        title=title,
    )


def plot_pao_dos(
    data: Any,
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
    """Plot a PAO DOS table through the PAO plot entry point."""

    return plot_dos(
        data,
        output,
        show=show,
        force=force,
        energy_min=energy_min,
        energy_max=energy_max,
        energy_unit=energy_unit,
        figsize=figsize,
        dpi=dpi,
        title=title,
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
    yscale: str = "linear",
    linthresh: float | None = None,
    diagonal_only: bool = False,
    column: str | None = None,
    temperature: float | None = None,
    mu: float | None = None,
    figsize: tuple[float, float] | None = None,
    dpi: int = 300,
    title: str | None = None,
) -> Path:
    """Plot one generic PAO result table using its kind-specific layout."""

    if not data.rows:
        raise InputError("cannot plot empty PAO result data")
    if kind != "sigma" and (yscale != "linear" or linthresh is not None):
        raise InputError(
            f"y-axis scale is not supported for PAO {kind} plots",
            hint="use it with eps or sigma plots",
        )
    if kind == "pdos":
        return _plot_pdos(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "sigma":
        return _plot_sigma(
            data,
            output,
            show=show,
            force=force,
            component=component,
            part=part,
            yscale=yscale,
            linthresh=linthresh,
            diagonal_only=diagonal_only,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "derived":
        return _plot_derived(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "jdos":
        return _plot_curve_columns(
            data,
            output,
            "jdos_total",
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            plot_title=title,
        )
    if kind == "emissivity":
        return _plot_emissivity(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "emist":
        return _plot_emist(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "transport":
        return _plot_transport(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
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
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "pbands":
        return _plot_pbands(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "bocc":
        return _plot_bocc(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "berry":
        return _plot_berry(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "chern":
        return _plot_chern(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "wilson":
        return _plot_wilson(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "weyl":
        return _plot_weyl(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "hall-ac":
        return _plot_hall_ac(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "polarization":
        return _plot_polarization(
            data,
            output,
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            title=title,
        )
    if kind == "cond":
        return _plot_curve_columns(
            data,
            output,
            "sigma",
            show=show,
            force=force,
            figsize=figsize,
            dpi=dpi,
            plot_title=title,
        )
    if kind == "linresp":
        return _plot_curve_columns(
            data,
            output,
            "chi",
            show=show,
            force=force,
            title=_linresp_title(data),
            figsize=figsize,
            dpi=dpi,
            plot_title=title,
        )
    raise InputError(
        f"cannot plot PAO result kind {kind!r}",
        hint="expected a supported PAO result table",
    )
