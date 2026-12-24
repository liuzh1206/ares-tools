"""绘图公共设置、后端选择、保存和 --show 行为。"""

from __future__ import annotations

import io
import math
import os
import sys
from pathlib import Path
from typing import Any

from ares_tools.core.errors import (
    InputError,
    OptionalDependencyError,
    UsageError,
)
from ares_tools.core.fs import write_bytes

HARTREE_TO_EV = 27.211386245988
_IMAGE_FORMATS = {
    ".png": "png",
    ".pdf": "pdf",
    ".svg": "svg",
}
_PLOT_HINT = 'python -m pip install "ares-tools[plot]"'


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

    try:
        import matplotlib
    except ImportError as error:
        raise OptionalDependencyError(
            "matplotlib is required for plotting",
            hint=_PLOT_HINT,
        ) from error

    if not show or not display_available():
        matplotlib.use("Agg", force=True)

    try:
        import matplotlib.pyplot as plt
    except ImportError as error:
        if show and display_available():
            try:
                matplotlib.use("Agg", force=True)
                import matplotlib.pyplot as plt
            except ImportError as fallback_error:
                raise OptionalDependencyError(
                    "matplotlib plotting backend is not available",
                    hint=_PLOT_HINT,
                ) from fallback_error
        else:
            raise OptionalDependencyError(
                "matplotlib is required for plotting",
                hint=_PLOT_HINT,
            ) from error
    return plt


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
        buffer = io.BytesIO()
        figure.savefig(buffer, format=image_format)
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
