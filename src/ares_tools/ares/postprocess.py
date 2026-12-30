"""Post-processing result kinds available from an ARES or ARES-EPC input.

The rules mirror the current ARES/ARES-EPC assignment of features to result
files.  They are an availability inventory for the menus and CLI, not a
replacement for ARES's own input validation.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

__all__ = [
    "available_bands_kinds",
    "available_dos_kinds",
    "available_epc_kinds",
    "available_optics_kinds",
    "available_pao_kinds",
]

_PAO_KIND_ORDER = (
    "bands",
    "bands-eigen",
    "dos",
    "pdos",
    "pdos-manifest",
    "eps",
    "sigma",
    "derived",
    "jdos",
    "emissivity",
    "emist",
    "transport",
    "sigma-dc",
    "hall",
    "nernst",
    "mobility",
    "pbands",
    "bocc",
    "berry",
    "chern",
    "wilson",
    "weyl",
    "hall-ac",
    "polarization",
    "cond",
    "linresp",
)
_EPC_KIND_ORDER = (
    "phonon-spectrum",
    "phonon-spectrum-connected",
    "phonon-dos",
    "phonon-dos-projected",
    "phonon-thermal",
    "alpha2f",
    "total-lambda",
    "mode-coupling",
    "electron-self-energy",
    "sc-mad",
    "sc-mcmillan",
    "sc-eliashberg",
    "sc-eliashberg-search",
    "sc-eliashberg-gap",
)


def available_bands_kinds(document: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the native ARES band/eigenvalue results an input writes."""

    calculation = _calculation(document)
    if not _writes_artifacts(document):
        return ()
    output = _section(document, "output")
    eigen_connected = calculation not in {"md", "optics"}
    save_eigen = _pick(
        output.get("save_eigen"),
        default=True,
        connected=eigen_connected,
    )
    save_bands = _pick(
        output.get("save_bands"),
        default=calculation == "bands",
        connected=calculation in {"bands", "nscf"},
    )
    kinds: list[str] = []
    if save_bands:
        kinds.append("bands")
    if save_eigen:
        kinds.append("eigen")
    return tuple(kinds)


def available_dos_kinds(document: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the native ARES total/projected DOS results an input writes."""

    calculation = _calculation(document)
    if not _writes_artifacts(document):
        return ()
    output = _section(document, "output")
    if calculation in {"dos", "pdos"}:
        save_dos = _pick(output.get("save_dos"), default=True, connected=True)
        save_proj = _pick(output.get("save_proj"), default=True, connected=True)
    elif calculation == "nscf":
        save_dos = _pick(output.get("save_dos"), default=False, connected=True)
        # `save_proj` is not connected for nscf, and Bands writes projected
        # bands (`bands.proj.dat`) rather than a PDOS table.
        save_proj = False
    else:
        save_dos = False
        save_proj = False
    kinds: list[str] = []
    if save_dos:
        kinds.append("total")
    if save_proj:
        kinds.append("pdos")
    return tuple(kinds)


def available_optics_kinds(document: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the native ARES optics result an input writes."""

    calculation = _calculation(document)
    if not _writes_artifacts(document) or calculation != "optics":
        return ()
    output = _section(document, "output")
    save_optics = _pick(output.get("save_optics"), default=True, connected=True)
    return ("optics",) if save_optics else ()


def available_pao_kinds(document: Mapping[str, Any]) -> tuple[str, ...]:
    """Return the supported ares-pao results an effective input enables."""

    pao = _section(document, "pao")
    if not pao:
        return ()
    output = _section(document, "output")
    writes = _writes_artifacts(document)
    if not writes:
        return ()
    enabled: set[str] = set()

    # Bands follow the input [kpoints] line path; the snapshot may supply it
    # for a minimal PAO input, which the caller resolves before this function.
    if pao.get("pao_bands") is True and _has_line_kpoints(document):
        save_bands = _pick(output.get("save_bands"), default=True, connected=True)
        save_eigen = _pick(output.get("save_eigen"), default=True, connected=True)
        if save_bands:
            enabled.add("bands")
        if save_eigen:
            enabled.add("bands-eigen")

    if pao.get("pao_dos") is True:
        save_dos = _pick(output.get("save_dos"), default=True, connected=True)
        save_proj = _pick(output.get("save_proj"), default=True, connected=True)
        if save_dos:
            enabled.add("dos")
        if save_proj:
            enabled.update({"pdos", "pdos-manifest"})

    if pao.get("pao_optics") is True:
        enabled.update({"eps", "sigma", "derived", "jdos"})
        if pao.get("pao_emissivity") is True:
            enabled.update({"emissivity", "emist"})
    if pao.get("pao_transport") is True:
        enabled.add("transport")
    if pao.get("pao_conductivity") is True:
        enabled.add("cond")
    if any(pao.get(key) is True for key in ("pao_kappa", "pao_hall", "pao_mobility")):
        enabled.add("sigma-dc")
    if pao.get("pao_hall") is True:
        enabled.update({"hall", "nernst"})
    if pao.get("pao_mobility") is True:
        enabled.add("mobility")
    if pao.get("pao_band_occ") is True:
        enabled.add("bocc")
    if pao.get("pao_pbands") is not None:
        enabled.add("pbands")

    if pao.get("pao_topology") is True:
        mode = pao.get("pao_topology_mode", "berry")
        if mode in {"berry", "chern", "wilson", "weyl"}:
            enabled.add(str(mode))
        elif mode == "linear_response":
            enabled.add("linresp")
        elif mode in {"spin_hall", "orbital_hall", "anomalous_hall"} and (
            pao.get("pao_response_do_ac") is True
        ):
            enabled.add("hall-ac")
        elif mode == "berry_phase" and pao.get("pao_resta") is True:
            enabled.add("polarization")

    return tuple(kind for kind in _PAO_KIND_ORDER if kind in enabled)


def available_epc_kinds(source: object) -> tuple[str, ...]:
    """Return the ARES-EPC results an EPC control input requests."""

    values = source if isinstance(source, Mapping) else getattr(source, "values", None)
    if not isinstance(values, Mapping):
        return ()
    calc_type = _raw(values.get("calcType", "phonon")).lower()
    calc_run = _raw(values.get("calcRun", "preprocess")).lower()
    calc_method = _raw(values.get("calcMethod", "nondiagonal")).lower()
    enabled: set[str] = set()

    if calc_type in {"phonon", "elph"}:
        if calc_run != "postprocess":
            return ()
        if calc_type == "phonon":
            if _epc_bool(values, "calcPhononSpectrum"):
                enabled.update({"phonon-spectrum", "phonon-spectrum-connected"})
            if _epc_bool(values, "calcPhononDos"):
                enabled.update({"phonon-dos", "phonon-dos-projected"})
            if _epc_bool(values, "calcPhononThermal"):
                enabled.add("phonon-thermal")
        else:
            has_lambda = _epc_bool(values, "calcElphLambda")
            if _epc_bool(values, "calcElphAlpha2F"):
                enabled.add("alpha2f")
            if has_lambda:
                enabled.add("total-lambda")
            if has_lambda or _epc_bool(values, "calcElphPhononSelfEnergy"):
                enabled.add("mode-coupling")
            if _epc_bool(values, "calcElphElectronSelfEnergy"):
                enabled.add("electron-self-energy")
    elif calc_type == "superconductor":
        if calc_method == "mad":
            enabled.add("sc-mad")
        elif calc_method == "mcmillan":
            enabled.add("sc-mcmillan")
        elif calc_method == "eliashberg":
            enabled.update({"sc-eliashberg", "sc-eliashberg-gap"})
            if _epc_bool(values, "scEliashbergTcSearch", default=True):
                enabled.add("sc-eliashberg-search")

    return tuple(kind for kind in _EPC_KIND_ORDER if kind in enabled)


def _calculation(document: Mapping[str, Any]) -> str:
    control = _section(document, "control")
    value = control.get("calculation", "scf")
    return value if isinstance(value, str) else "scf"


def _section(document: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = document.get(key)
    return value if isinstance(value, Mapping) else {}


def _writes_artifacts(document: Mapping[str, Any]) -> bool:
    control = _section(document, "control")
    return control.get("disk_io", "default") != "none"


def _pick(explicit: object, *, default: bool, connected: bool) -> bool:
    if isinstance(explicit, bool):
        return explicit and connected
    return default and connected


def _has_line_kpoints(document: Mapping[str, Any]) -> bool:
    kpoints = document.get("kpoints")
    return isinstance(kpoints, Mapping) and kpoints.get("mode") == "line"


def _raw(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().strip('"').strip("'")


def _epc_bool(
    values: Mapping[str, object],
    key: str,
    *,
    default: bool = False,
) -> bool:
    value = values.get(key)
    if value is None:
        return default
    return _raw(value).lower() in {"true", "1"}
