"""Shared helpers for PAO result plotting."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset
from ares_tools.plotting._common import finalize_figure as _common_finalize_figure

_PARTS = ("real", "imag")
_TENSOR_COMPONENTS = ("xx", "yy", "zz", "xy", "xz", "yz")
_DIAGONAL_COMPONENTS = ("xx", "yy", "zz")


def _finalize_figure(pyplot: Any, figure: Any, **kwargs: Any) -> Path:
    """Dispatch finalization through the package module for monkeypatch compatibility."""

    package = sys.modules.get("ares_tools.plotting.pao")
    finalize = getattr(package, "finalize_figure", None) if package is not None else None
    if not callable(finalize):
        finalize = _common_finalize_figure
    return finalize(pyplot, figure, **kwargs)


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


def _pretty_label(name: str) -> str:
    mapping = {
        "jdos_total": "JDOS",
        "sigma": r"$\sigma$",
        "chi": r"$\chi$",
        "mu_ev": r"$\mu$ (eV)",
        "mu_ha": r"$\mu$ (Ha)",
    }
    return mapping.get(name, name)


def _axis_label(name: str) -> str:
    if name == "energy_ev":
        return "Energy (eV)"
    if name == "energy_ha":
        return "Energy (Ha)"
    return _pretty_label(name)


def _close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-6, abs_tol=1e-9)


def _linresp_title(data: Dataset) -> str | None:
    label = data.metadata.get("label")
    kind = data.metadata.get("kind")
    if isinstance(label, str) and label:
        return f"Linear response: {label}" + (f" ({kind})" if isinstance(kind, str) else "")
    return None
