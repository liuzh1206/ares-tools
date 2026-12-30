"""Read the calculation state of an ARES input for menus and result selection.

The state view is read-only.  It follows ARES2026's single input-reading rule
for PAO entries: an input with only ``[control]`` ``prefix``/``outdir`` (and no
``structure``/``species``) is layered on the source run's
``<outdir>/<prefix>.input.toml`` snapshot.  Only the blocks a PAO entry reads
are merged: ``control``, ``output`` and ``pao`` always, and ``kpoints`` from the
input when present.  ``pao`` and ``kpoints`` replace their snapshot tables;
``control`` and ``output`` merge key by key.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ares_tools.ares.config import load as load_config
from ares_tools.core.errors import InputError

__all__ = [
    "AresInputState",
    "effective_input_document",
    "load_input_state",
    "merge_snapshot",
]

_CONTROL = "control"
_PREFIX = "prefix"
_OUTDIR = "outdir"
_DEFAULT_PREFIX = "ares"
_DEFAULT_OUTDIR = "./"


@dataclass(frozen=True)
class AresInputState:
    """Normalized calculation state of one ARES input file."""

    path: Path
    document: Mapping[str, Any]
    calculation: str
    calculation_present: bool
    prefix: str
    outdir: str
    outdir_path: Path
    kpoints: Mapping[str, Any] | None
    nbnd: int | None
    nspin: int
    lspinorb: bool
    output: Mapping[str, Any]
    pao: Mapping[str, Any]
    minimal_pao: bool
    snapshot_path: Path

    @property
    def has_pao_block(self) -> bool:
        """Whether the input carries a ``[pao]`` table."""

        return "pao" in self.document

    @property
    def has_kpoints_line(self) -> bool:
        """Whether the input declares a line k-point path."""

        return isinstance(self.kpoints, Mapping) and self.kpoints.get("mode") == "line"

    def summary(self) -> str:
        """Return a short calculation-state description for menus."""

        calculation = self.calculation if self.calculation_present else "(unset)"
        parts = [
            f"calculation={calculation}",
            f"prefix={self.prefix}",
            f"outdir={self.outdir}",
        ]
        if isinstance(self.kpoints, Mapping):
            mode = self.kpoints.get("mode")
            parts.append(f"kpoints={mode if isinstance(mode, str) else 'set'}")
        parts.append(f"nspin={self.nspin}")
        if self.nbnd is not None:
            parts.append(f"nbnd={self.nbnd}")
        if self.lspinorb:
            parts.append("lspinorb=true")
        if self.minimal_pao:
            parts.append("snapshot-layered")
        return ", ".join(parts)


def load_input_state(path: str | Path) -> AresInputState:
    """Load one ARES input and return its normalized calculation state."""

    source = Path(path).resolve()
    document = load_config(source)
    control = document.get(_CONTROL)
    if control is None:
        control = {}
    if not isinstance(control, Mapping):
        raise InputError(f"configuration file {source}: field {_CONTROL!r} must be a table")
    prefix = _config_text(control, _PREFIX, _DEFAULT_PREFIX, source)
    outdir = _config_text(control, _OUTDIR, _DEFAULT_OUTDIR, source)
    outdir_path = _resolve_path_value(outdir, source.parent)
    system = document.get("system")
    if not isinstance(system, Mapping):
        system = {}
    output = document.get("output")
    if not isinstance(output, Mapping):
        output = {}
    pao = document.get("pao")
    if not isinstance(pao, Mapping):
        pao = {}
    calculation = control.get("calculation", "scf")
    if not isinstance(calculation, str):
        calculation = "scf"
    nbnd_value = system.get("nbnd")
    nbnd = nbnd_value if _positive_int(nbnd_value) else None
    nspin_value = system.get("nspin", 1)
    nspin = nspin_value if nspin_value in (1, 2, 4) and not isinstance(nspin_value, bool) else 1
    lspinorb = system.get("lspinorb") is True
    kpoints = document.get("kpoints")
    if not isinstance(kpoints, Mapping):
        kpoints = None
    return AresInputState(
        path=source,
        document=document,
        calculation=calculation,
        calculation_present="calculation" in control,
        prefix=prefix,
        outdir=outdir,
        outdir_path=outdir_path,
        kpoints=kpoints,
        nbnd=nbnd,
        nspin=nspin,
        lspinorb=lspinorb,
        output=output,
        pao=pao,
        minimal_pao=(
            _PREFIX in control
            and _OUTDIR in control
            and "structure" not in control
            and "species" not in document
        ),
        snapshot_path=outdir_path / f"{prefix}.input.toml",
    )


def effective_input_document(state: AresInputState) -> Mapping[str, Any]:
    """Return the effective ARES input, merging a PAO snapshot when layered."""

    if not state.minimal_pao:
        return state.document
    if not state.snapshot_path.is_file():
        return state.document
    snapshot = load_config(state.snapshot_path)
    return merge_snapshot(snapshot, state.document)


def merge_snapshot(
    snapshot: Mapping[str, Any],
    layer: Mapping[str, Any],
) -> dict[str, Any]:
    """Overlay one PAO input layer on its source snapshot as ARES2026 does."""

    merged = copy.deepcopy(dict(snapshot))
    snap_control = merged.get(_CONTROL)
    if not isinstance(snap_control, Mapping):
        snap_control = {}
    layer_control = layer.get(_CONTROL)
    if not isinstance(layer_control, Mapping):
        layer_control = {}
    control = copy.deepcopy(dict(snap_control))
    control.update(copy.deepcopy(dict(layer_control)))
    merged[_CONTROL] = control

    snap_output = merged.get("output")
    if not isinstance(snap_output, Mapping):
        snap_output = {}
    layer_output = layer.get("output")
    if isinstance(layer_output, Mapping):
        output = copy.deepcopy(dict(snap_output))
        output.update(copy.deepcopy(dict(layer_output)))
        merged["output"] = output
    elif snap_output:
        merged["output"] = copy.deepcopy(dict(snap_output))
    else:
        merged.pop("output", None)

    if "pao" in layer:
        merged["pao"] = copy.deepcopy(layer["pao"])
    if "kpoints" in layer:
        merged["kpoints"] = copy.deepcopy(layer["kpoints"])
    return merged


def _config_text(
    control: Mapping[str, Any],
    key: str,
    default: str,
    source: Path,
) -> str:
    value = control.get(key, default)
    if not isinstance(value, str) or not value:
        raise InputError(
            f"configuration file {source}: field {_CONTROL}.{key} must be a non-empty string"
        )
    return value


def _resolve_path_value(value: str, base: Path) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (base / path).resolve()


def _positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
