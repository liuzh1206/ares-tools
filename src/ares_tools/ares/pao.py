"""PAO projection, U/V solve and property-input rules.

This module owns the current ARES PAO field groups and the three functional
stages used by the CLI: projection, U/V solve and properties. It does not read
or write files and does not run ARES.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from ares_tools.core.errors import InputError

__all__ = [
    "PAO_ASSEMBLY_KEYS",
    "PAO_PROPERTY_DEFAULTS",
    "PAO_PROPERTY_FLAGS",
    "PAO_RUN_ONLY_KEYS",
    "PAO_PATH_KEYS",
    "PAO_UV_KEYS",
    "check_pao_model_source",
    "merge_pao_properties",
    "pao_has_property_tasks",
    "validate_pao_model_intent",
]

PAO_ASSEMBLY_KEYS = frozenset(
    {
        "pao_basis",
        "pao_threshold",
        "pao_shift",
        "pao_nspinor",
        "pao_basispath",
        "pao_basis_preset",
        "pao_basis_shells",
        "pao_pseudo_orbitals",
        "pao_shift_eta_ev",
    }
)

PAO_RUN_ONLY_KEYS = frozenset(
    {
        "pao_acbn0",
        "pao_acbn0_max_iter",
        "pao_acbn0_tol",
        "pao_acbn0_mixing",
        "pao_eacbn0",
        "pao_eacbn0_max_iter",
        "pao_eacbn0_tol",
        "pao_eacbn0_mixing",
        "pao_eacbn0_v_cutoff",
        "pao_eacbn0_v_init",
        "pao_eacbn0_pairs",
        "pao_acbn0_restart",
        "pao_acbn0_restart_dir",
        "pao_hubbard_card",
        "pao_sparse",
    }
)

PAO_UV_KEYS = PAO_RUN_ONLY_KEYS - {"pao_sparse"}

PAO_PATH_KEYS = (
    "pao_basispath",
    "pao_pbands",
    "pao_topology_path",
    "pao_berry_track_path",
    "pao_atomic_proj",
    "pao_wavefunction",
    "pao_scattering",
    "pao_eacbn0_pairs",
    "pao_acbn0_restart_dir",
)

PAO_PROPERTY_FLAGS: tuple[tuple[str, str], ...] = (
    ("pao_hk", "--pao-hk"),
    ("pao_z2pack", "--pao-z2pack"),
    ("pao_bands", "--pao-bands"),
    ("pao_dos", "--pao-dos"),
    ("pao_optics", "--pao-optics"),
    ("pao_transport", "--pao-transport"),
    ("pao_topology", "--pao-topology"),
    ("pao_band_occ", "--pao-band-occ"),
    ("pao_effective_mass", "--pao-effective-mass"),
    ("pao_density", "--pao-density"),
    ("pao_ipr", "--pao-ipr"),
    ("pao_kappa", "--pao-kappa"),
    ("pao_hall", "--pao-hall"),
    ("pao_mobility", "--pao-mobility"),
    ("pao_emissivity", "--pao-emissivity"),
    ("pao_conductivity", "--pao-conductivity"),
)

_PAO_PROPERTY_BOOLEANS = frozenset(
    {
        "pao_hk",
        "pao_z2pack",
        "pao_optics",
        "pao_conductivity",
        "pao_transport",
        "pao_kappa",
        "pao_hall",
        "pao_mobility",
        "pao_band_occ",
        "pao_topology",
        "pao_bands",
        "pao_dos",
        "pao_effective_mass",
        "pao_density",
        "pao_ipr",
    }
)

# Defaults copied from ARES2026 `crates/ares-io/src/config/pao.rs` (PaoConfig::default),
# commit 762b363c3. They are written only when a task in the group is selected and the
# field is absent, so explicit source values and command-line overrides win.
_PAO_DOS_DEFAULTS = MappingProxyType(
    {
        "pao_dos_energy": [-10.0, 2.0, 1000.0],
        "pao_dos_delta": 0.01,
    }
)
_PAO_OPTICS_DEFAULTS = MappingProxyType(
    {
        "pao_optics_energy": [0.0, 10.0, 501.0],
        "pao_optics_eta_ev": 0.1,
        "pao_optics_intrasmear_ev": 0.05,
        "pao_optics_degauss_ev": 0.1,
        "pao_jdos_smeartype": "gauss",
    }
)
_PAO_TRANSPORT_DEFAULTS = MappingProxyType(
    {
        "pao_transport_energy": [-2.0, 2.0, 500.0],
        "pao_temperature_k": 300.0,
        "pao_tau_fs": 10.0,
    }
)
_PAO_CONDUCTIVITY_DEFAULTS = MappingProxyType(
    {
        "pao_conductivity_energy": [-10.0, 2.0, 1000.0],
        "pao_conductivity_delta_ev": 0.01,
        "pao_temperature_k": 300.0,
        "pao_tau_fs": 10.0,
    }
)
_PAO_TOPOLOGY_DEFAULTS = MappingProxyType(
    {
        "pao_topology_mode": "berry",
        "pao_topology_plane": "xy",
        "pao_topology_search": [8, 8, 8],
        "pao_topology_k3": 0.0,
    }
)
_PAO_DOPING_DEFAULTS = MappingProxyType(
    {
        "pao_doping_energy": [-1.0, 1.0, 1000.0],
        "pao_temperature_k": 300.0,
    }
)
PAO_PROPERTY_DEFAULTS = MappingProxyType(
    {
        "pao_dos": _PAO_DOS_DEFAULTS,
        "pao_optics": _PAO_OPTICS_DEFAULTS,
        "pao_emissivity": _PAO_OPTICS_DEFAULTS,
        "pao_transport": _PAO_TRANSPORT_DEFAULTS,
        "pao_kappa": _PAO_TRANSPORT_DEFAULTS,
        "pao_hall": _PAO_TRANSPORT_DEFAULTS,
        "pao_mobility": _PAO_TRANSPORT_DEFAULTS,
        "pao_conductivity": _PAO_CONDUCTIVITY_DEFAULTS,
        "pao_topology": _PAO_TOPOLOGY_DEFAULTS,
        "pao_doping": _PAO_DOPING_DEFAULTS,
    }
)


def apply_pao_property_defaults(pao: dict[str, Any]) -> None:
    """Fill missing basic controls for property tasks selected in ``pao``."""

    for task, defaults in PAO_PROPERTY_DEFAULTS.items():
        selected = pao.get(task) is not None if task == "pao_doping" else pao.get(task) is True
        if not selected:
            continue
        for key, value in defaults.items():
            if key not in pao:
                pao[key] = copy.deepcopy(value)


_PAO_PROPERTY_KEYS = frozenset(
    {
        "pao_pbands",
        "pao_fermi_surface",
        "pao_doping",
        "pao_wavefunction",
    }
)

_PROPERTY_MESSAGE = (
    "pao_hk, pao_z2pack, pao_topology, pao_bands, pao_dos, pao_optics, "
    "pao_transport, pao_band_occ, pao_pbands, pao_effective_mass, "
    "pao_fermi_surface, pao_density, pao_ipr, pao_doping, pao_wavefunction, "
    "pao_kappa, pao_hall or pao_mobility"
)


def pao_has_property_tasks(pao: Mapping[str, Any]) -> bool:
    """Return whether the PAO table requests at least one property pass."""

    return any(pao.get(key) is True for key in _PAO_PROPERTY_BOOLEANS) or any(
        key in pao for key in _PAO_PROPERTY_KEYS
    )


def validate_pao_model_intent(pao: Mapping[str, Any], intent: str) -> None:
    """Validate the projection or U/V-solve intent of a PAO model input."""

    if intent not in {"projection", "uv"}:
        raise InputError(f"unsupported PAO model intent {intent!r}")
    if pao_has_property_tasks(pao):
        raise InputError(
            "PAO projection and U/V inputs cannot contain property tasks",
            hint="move pao_hk/pao_dos/pao_optics/... to pao properties",
        )
    uv_keys = sorted(set(pao) & PAO_UV_KEYS)
    if intent == "projection" and uv_keys:
        raise InputError(
            "PAO projection input includes U/V iteration fields: " + ", ".join(uv_keys),
            hint="use pao uv for U/V iteration",
        )
    if intent == "uv" and not (pao.get("pao_acbn0") is True or pao.get("pao_eacbn0") is True):
        raise InputError(
            "PAO U/V solve input requires pao_acbn0 = true or pao_eacbn0 = true",
            hint="use --pao-acbn0; add --pao-eacbn0 for U/V",
        )


def check_pao_model_source(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and return a copy of the PAO table from an existing model input."""

    control = document.get("control")
    by_control = None
    if isinstance(control, Mapping):
        by_control = control.get("calculation")
    if not isinstance(control, Mapping) or by_control != "pao":
        raise InputError(
            "PAO properties require an existing PAO model input",
            hint="use pao projection or pass an input with calculation = pao",
        )
    pao = document.get("pao")
    if not isinstance(pao, Mapping):
        raise InputError(
            "PAO model input has no [PAO] section",
            hint="use an input generated by pao projection",
        )
    mode = pao.get("pao_mode")
    if mode != "run":
        raise InputError(
            "PAO property input requires a model with pao_mode = run",
            hint=(f"source [PAO] uses pao_mode = {mode!r}; generate it with pao projection"),
        )
    return dict(pao)


def merge_pao_properties(
    source_pao: Mapping[str, Any],
    *,
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate the standalone ares-pao property table from a projection input."""

    merged = dict(source_pao)
    for key in PAO_ASSEMBLY_KEYS | PAO_RUN_ONLY_KEYS:
        merged.pop(key, None)
    merged.update(overrides or {})
    merged["pao_mode"] = "files"
    if not pao_has_property_tasks(merged):
        raise InputError(
            "PAO properties input requires at least one property task",
            hint=f"enable one of: {_PROPERTY_MESSAGE}",
        )
    apply_pao_property_defaults(merged)
    return merged
