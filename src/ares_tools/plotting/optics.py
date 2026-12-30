"""光学谱图。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    finalize_figure,
    import_pyplot,
    resolve_image_path,
)
from ares_tools.results.optics import OPTICS_COMPONENTS, OpticsData

__all__ = ["plot_optics"]

_PARTS = ("real", "imag")
_REAL_COLOR = "#0072B2"
_IMAG_COLOR = "#D55E00"


def _plot_component_panels(
    pyplot: Any,
    components: Sequence[str],
    *,
    ylabel: str,
    draw: Callable[[Any, str], None],
) -> Any:
    """Draw one independent panel per tensor component."""

    count = len(components)
    columns = 1 if count == 1 else 2
    rows = (count + columns - 1) // columns
    figsize = (5.6, 4.2) if count == 1 else (7.2, 2.6 * rows)
    figure, axes = pyplot.subplots(
        rows,
        columns,
        sharex=True,
        squeeze=False,
        figsize=figsize,
    )
    grid = axes.ravel()
    for axis, component in zip(grid[:count], components, strict=True):
        draw(axis, component)
        axis.set_title(component)
        axis.set_ylabel(ylabel)
    for axis in grid[count:]:
        axis.set_visible(False)
    for axis in axes[-1, :]:
        axis.set_xlabel("Energy (eV)")
    figure.tight_layout()
    return figure


def plot_optics(
    data: OpticsData,
    output: str | Path | None = None,
    *,
    show: bool = False,
    force: bool = False,
    component: str = "all",
    part: str = "both",
) -> Path:
    """Plot one or all components of an ARES optics table."""

    if not data.rows:
        raise InputError("cannot plot empty optics data")
    if component != "all" and component not in OPTICS_COMPONENTS:
        raise InputError(
            f"unsupported optics component: {component!r}",
            hint="choose all, xx, yy, zz, xy, xz, or yz",
        )
    if part not in {*_PARTS, "both"}:
        raise InputError(
            f"unsupported optics part: {part!r}",
            hint="choose real, imag, or both",
        )

    selected_parts = _PARTS if part == "both" else (part,)
    selected_components = OPTICS_COMPONENTS if component == "all" else (component,)
    output_path, image_format = resolve_image_path(output, "optics.png")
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
