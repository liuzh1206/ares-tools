"""光学谱图。"""

from __future__ import annotations

from pathlib import Path

from ares_tools.core.errors import InputError
from ares_tools.plotting._common import (
    finalize_figure,
    import_pyplot,
    resolve_image_path,
)
from ares_tools.results.optics import OPTICS_COMPONENTS, OpticsData
from ares_tools.results.pao import PaoEpsData

__all__ = ["plot_optics"]

_PARTS = ("real", "imag")


def plot_optics(
    data: OpticsData | PaoEpsData,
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
    figure, axes = pyplot.subplots(
        len(selected_parts),
        1,
        sharex=True,
        squeeze=False,
        figsize=(6.4, 4.2 * len(selected_parts)),
    )
    axis_rows = axes[:, 0]
    energies = [row.energy_ev for row in data.rows]

    for axis, current_part in zip(axis_rows, selected_parts, strict=True):
        for component_name in selected_components:
            index = OPTICS_COMPONENTS.index(component_name)
            values = [
                (row.eps1 if current_part == "real" else row.eps2)[index] for row in data.rows
            ]
            axis.plot(energies, values, linewidth=1.0, label=component_name)
        axis.set_ylabel("Re ε" if current_part == "real" else "Im ε")
        if len(selected_components) > 1:
            axis.legend(fontsize=8, title="component")

    axis_rows[-1].set_xlabel("Energy (eV)")
    figure.tight_layout()
    return finalize_figure(
        pyplot,
        figure,
        output=output_path,
        image_format=image_format,
        show=show,
        force=force,
    )
