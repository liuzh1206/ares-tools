"""光学谱图。"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    OPTICS_IMAG_COLOR as _IMAG_COLOR,
)
from ares_tools.plotting._common import (
    OPTICS_REAL_COLOR as _REAL_COLOR,
)
from ares_tools.plotting._common import (
    ZERO_LINE_COLOR,
    apply_y_scale,
    finalize_figure,
    import_pyplot,
    resolve_image_path,
)
from ares_tools.results.optics import OPTICS_COMPONENTS, OpticsData

__all__ = ["plot_optics"]

_PARTS = ("real", "imag")
_PART_TITLES = {"real": "Re", "imag": "Im"}
_DIAGONAL_COMPONENTS = ("xx", "yy", "zz")


def _plot_component_panels(
    pyplot: Any,
    components: Sequence[str],
    parts: Sequence[str],
    *,
    part_labels: Mapping[str, str],
    yscale: str = "linear",
    linthresh: float | None = None,
    draw: Callable[[Any, str, str], None],
) -> Any:
    """Draw one independent panel per tensor component and Re/Im part."""

    panels = [(component, part) for component in components for part in parts]
    count = len(panels)
    component_columns = 1 if len(components) == 1 else 2
    columns = component_columns * len(parts)
    rows = (count + columns - 1) // columns
    width = 6.0 if count == 1 else (8.4 if columns <= 2 else 12.0)
    height = max(3.6, 2.7 * rows)
    figure, axes = pyplot.subplots(
        rows,
        columns,
        sharex=True,
        squeeze=False,
        figsize=(width, height),
    )
    grid = axes.ravel()
    for axis, (component, part) in zip(grid[:count], panels, strict=True):
        axis.margins(x=0)
        draw(axis, component, part)
        title = component if len(parts) == 1 else f"{component} ({_PART_TITLES[part]})"
        axis.set_title(title)
        axis.set_ylabel(part_labels[part])
        apply_y_scale(axis, yscale, linthresh)
        if yscale != "log":
            y_vals = [float(value) for line in axis.lines for value in line.get_ydata()]
            if y_vals and min(y_vals) <= 0.0 <= max(y_vals):
                axis.axhline(0.0, color=ZERO_LINE_COLOR, linewidth=0.65, zorder=0)
    for axis in grid[count:]:
        axis.set_visible(False)
    for axis in axes[-1, :]:
        axis.set_xlabel("Energy (eV)")
    figure.tight_layout(pad=0.9, h_pad=0.9, w_pad=0.8)
    return figure


def plot_optics(
    data: OpticsData,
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
    if component == "all":
        selected_components = _DIAGONAL_COMPONENTS if diagonal_only else OPTICS_COMPONENTS
    else:
        selected_components = (component,)
    output_path, image_format = resolve_image_path(output, "optics.png")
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
