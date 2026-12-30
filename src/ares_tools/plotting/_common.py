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
_Y_SCALES = ("linear", "log", "symlog")
_DEFAULT_SYMLOG_LINTHRESH = 0.1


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


def _is_decade_tick(value: float) -> bool:
    magnitude = abs(value)
    if magnitude == 0:
        return True
    exponent = math.log10(magnitude)
    return abs(exponent - round(exponent)) < 1e-9


def _power_of_ten_label(value: float, _position: float | None = None) -> str:
    if value == 0:
        return r"$\mathdefault{0}$"
    sign = "-" if value < 0 else ""
    exponent = math.log10(abs(value))
    if abs(exponent) < 1e-12:
        exponent = 0.0
    text = f"{exponent:.3f}".rstrip("0").rstrip(".")
    return rf"$\mathdefault{{{sign}10^{{{text}}}}}$"


def apply_y_scale(axis: Any, yscale: str, linthresh: float | None = None) -> None:
    """Apply a linear, log, or symlog y scale to one axes."""

    if yscale not in _Y_SCALES:
        raise InputError(
            f"unsupported y-axis scale: {yscale!r}",
            hint="choose linear, log, or symlog",
        )
    if linthresh is not None and yscale != "symlog":
        raise InputError(
            "linthresh is only valid for the symlog y scale",
            hint="use --yscale symlog, or remove --linthresh",
        )
    if yscale == "linear":
        return
    values = [float(value) for line in axis.lines for value in line.get_ydata()]
    finite = [value for value in values if math.isfinite(value)]
    threshold: float | None = None
    if yscale == "log":
        if any(value <= 0 for value in finite) or len(finite) != len(values):
            title = axis.get_title()
            where = f" for {title}" if title else ""
            raise InputError(
                f"log y scale requires positive data{where}",
                hint="use --yscale symlog or linear for data that reaches zero or is negative",
            )
        axis.set_yscale("log")
    else:
        threshold = _DEFAULT_SYMLOG_LINTHRESH if linthresh is None else linthresh
        if not math.isfinite(threshold) or threshold <= 0:
            raise InputError("symlog linthresh must be a positive finite number")
        axis.set_yscale("symlog", linthresh=threshold)
    if not finite:
        return
    view_low, view_high = axis.get_ylim()
    locator = axis.yaxis.get_major_locator()
    ticks = [float(tick) for tick in locator.tick_values(view_low, view_high)]
    visible_ticks = [tick for tick in ticks if view_low <= tick <= view_high]
    inside_linear = (
        yscale == "symlog"
        and threshold is not None
        and max(abs(view_low), abs(view_high)) <= threshold
    )
    if (
        len(visible_ticks) < 2
        or inside_linear
        or any(not _is_decade_tick(tick) for tick in visible_ticks)
    ):
        from matplotlib.ticker import FuncFormatter, MaxNLocator

        axis.yaxis.set_major_locator(MaxNLocator(nbins=5))
        axis.yaxis.set_major_formatter(FuncFormatter(_power_of_ten_label))
        axis.yaxis.set_minor_locator(MaxNLocator(nbins=25))
        return
    from matplotlib.ticker import LogLocator, SymmetricalLogLocator

    if yscale == "log":
        axis.yaxis.set_minor_locator(LogLocator(base=10, subs=tuple(range(2, 10)), numticks=100))
    else:
        assert threshold is not None
        axis.yaxis.set_minor_locator(
            SymmetricalLogLocator(
                base=10,
                linthresh=threshold,
                subs=tuple(range(2, 10)),
            )
        )


def apply_scientific_style(figure: Any, *, y_tick_marks: bool = True) -> None:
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
        if axis.get_yscale() == "linear":
            axis.yaxis.set_minor_locator(AutoMinorLocator())
        if not y_tick_marks:
            axis.tick_params(axis="y", which="both", left=False, right=False, length=0)
        if axis.get_xlabel():
            axis.tick_params(
                axis="x",
                which="minor",
                direction="in",
                top=True,
                length=2.0,
                width=0.6,
            )
            if axis.get_xscale() == "linear":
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
    y_tick_marks: bool = True,
) -> Path:
    """Save a figure atomically, optionally show it, and close it."""

    try:
        apply_scientific_style(figure, y_tick_marks=y_tick_marks)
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
