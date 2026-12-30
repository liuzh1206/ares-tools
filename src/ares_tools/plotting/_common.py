"""绘图公共设置、科研风格、后端选择、保存和 --show 行为。"""

from __future__ import annotations

import io
import math
import os
import sys
from pathlib import Path
from typing import Any

from ares_tools.core.errors import (
    InputError,
    UsageError,
)
from ares_tools.core.fs import write_bytes
from ares_tools.core.units import HARTREE_TO_EV as HARTREE_TO_EV

_IMAGE_FORMATS = {
    ".png": "png",
    ".pdf": "pdf",
    ".svg": "svg",
}
_SCIENTIFIC_FONT = "DejaVu Serif"


def resolve_image_path(
    output: str | Path | None,
    default_name: str,
) -> tuple[Path, str]:
    """Resolve an image output path and return its supported matplotlib format."""

    if output is None:
        path = Path(default_name)
    else:
        if str(output) == "-":
            raise UsageError(
                "plot output must be a file path",
                hint="use -o IMAGE, or use --show to display the figure",
            )
        path = Path(output)
    if path.suffix == "":
        path = path.with_suffix(".png")
    suffix = path.suffix.lower()
    if suffix not in _IMAGE_FORMATS:
        raise InputError(
            f"unsupported image format: {path.suffix or '(none)'}",
            hint="use a .png, .pdf, or .svg output path",
        )
    return path.resolve(), _IMAGE_FORMATS[suffix]


def import_pyplot(*, show: bool) -> Any:
    """Import matplotlib lazily, selecting Agg for headless/save-only runs."""

    import matplotlib

    if not show or not display_available():
        matplotlib.use("Agg", force=True)

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        if not (show and display_available()):
            raise
        matplotlib.use("Agg", force=True)
        import matplotlib.pyplot as plt
    return plt


def apply_scientific_style(figure: Any) -> None:
    """Apply the package's publication-style defaults to one figure."""

    from matplotlib.text import Text
    from matplotlib.ticker import AutoMinorLocator, NullLocator

    figure.set_facecolor("white")
    for axis in figure.axes:
        axis.grid(False, which="both")
        axis.tick_params(
            axis="both",
            which="major",
            direction="in",
            top=True,
            right=True,
            length=4.0,
            width=0.8,
            labelsize=9,
            pad=3,
        )
        axis.tick_params(
            axis="y",
            which="minor",
            direction="in",
            right=True,
            length=2.0,
            width=0.6,
        )
        axis.yaxis.set_minor_locator(AutoMinorLocator())
        if axis.get_xlabel():
            axis.tick_params(
                axis="x",
                which="minor",
                direction="in",
                top=True,
                length=2.0,
                width=0.6,
            )
            axis.xaxis.set_minor_locator(AutoMinorLocator())
        else:
            axis.xaxis.set_minor_locator(NullLocator())
        for spine in axis.spines.values():
            spine.set_linewidth(0.8)
            spine.set_color("black")
        axis.xaxis.label.set_fontfamily(_SCIENTIFIC_FONT)
        axis.xaxis.label.set_fontsize(10)
        axis.yaxis.label.set_fontfamily(_SCIENTIFIC_FONT)
        axis.yaxis.label.set_fontsize(10)
        axis.title.set_fontfamily(_SCIENTIFIC_FONT)
        axis.title.set_fontsize(10)
        for label in [*axis.get_xticklabels(), *axis.get_yticklabels()]:
            label.set_fontfamily(_SCIENTIFIC_FONT)
            label.set_fontsize(9)
        legend = axis.get_legend()
        if legend is not None:
            legend.set_frame_on(False)
            for text in legend.get_texts():
                text.set_fontfamily(_SCIENTIFIC_FONT)
            legend.get_title().set_fontfamily(_SCIENTIFIC_FONT)
    for text in figure.findobj(Text):
        text.set_fontfamily(_SCIENTIFIC_FONT)


def display_available() -> bool:
    """Return whether a graphical display is likely available."""

    if sys.platform.startswith("linux"):
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return True


def finalize_figure(
    pyplot: Any,
    figure: Any,
    *,
    output: Path,
    image_format: str,
    show: bool,
    force: bool,
) -> Path:
    """Save a figure atomically, optionally show it, and close it."""

    try:
        apply_scientific_style(figure)
        buffer = io.BytesIO()
        figure.savefig(buffer, format=image_format, dpi=300, bbox_inches="tight")
        write_bytes(output, buffer.getvalue(), force=force)
        if show and display_available():
            pyplot.show()
    finally:
        pyplot.close(figure)
    return output


def validate_energy_window(
    *,
    energy_min: float | None,
    energy_max: float | None,
    energy_unit: str | None,
) -> str | None:
    """Validate an optional two-sided energy window."""

    has_window = energy_min is not None or energy_max is not None
    if has_window and energy_unit is None:
        raise InputError("energy window requires an energy unit ('ha' or 'ev')")
    if energy_unit is not None and not has_window:
        raise InputError("energy unit requires an energy window")
    if energy_unit is not None and energy_unit not in {"ha", "ev"}:
        raise InputError("energy_unit must be 'ha' or 'ev'")
    for value in (energy_min, energy_max):
        if value is not None and not math.isfinite(float(value)):
            raise InputError("energy window bounds must be finite")
    if energy_min is not None and energy_max is not None and energy_min > energy_max:
        raise InputError("energy_min must not be greater than energy_max")
    return energy_unit
