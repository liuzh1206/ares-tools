"""PAO projection, U/V solve and property-input rules.

This module owns the current ARES PAO field groups and the three functional
stages used by the CLI: projection, U/V solve and properties. It does not read
or write files and does not run ARES.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from ares_tools.ares import vocabulary
from ares_tools.core.errors import InputError

__all__ = [
    "PAO_ASSEMBLY_KEYS",
    "PAO_ACBN0_DEFAULTS",
    "PAO_EACBN0_DEFAULTS",
    "PAO_PROJECTION_DEFAULTS",
    "PAO_MODEL_TRANSFORM_KEYS",
    "PAO_PROPERTY_DEFAULTS",
    "PAO_PROPERTY_FLAGS",
    "PAO_REMOVED_KEYS",
    "PAO_RUN_ONLY_KEYS",
    "PAO_PATH_KEYS",
    "PAO_UV_KEYS",
    "check_pao_model_source",
    "is_minimal_pao_input",
    "apply_pao_model_defaults",
    "merge_pao_properties",
    "pao_has_property_tasks",
    "reject_removed_pao_keys",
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
    }
)

PAO_UV_KEYS = PAO_RUN_ONLY_KEYS

PAO_REMOVED_KEYS = frozenset({"pao_mode", "pao_output"})
_PAO_REMOVED_SPELLINGS = {
    "pao_mode": "pao_mode",
    "PAOMOD": "pao_mode",
    "pao_output": "pao_output",
    "PAOOUT": "pao_output",
}
_PAO_ASSEMBLY_SOURCE_CALCULATIONS = frozenset(
    {"scf", "nscf", "bands", "dos", "pdos", "optics", "relax", "vc-relax", "pao"}
)

PAO_MODEL_TRANSFORM_KEYS = frozenset(
    {
        "pao_external",
        "pao_external_hubbard_u",
        "pao_efield",
        "pao_bfield",
        "pao_adhoc_soc",
        "pao_lambda_p_ev",
        "pao_lambda_d_ev",
        "pao_soc_theta",
        "pao_soc_phi",
        "pao_j_to_lm",
        "pao_doubling",
        "pao_cut",
        "pao_symmetrize",
    }
)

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

PAO_JDOS_SMEARTYPES: tuple[str, ...] = ("gauss", "lorentz")

_PAO_PROPERTY_BOOLEANS = frozenset(key for key, _flag in PAO_PROPERTY_FLAGS) | {
    "pao_hrs_full_fft",
}

# Defaults copied from ARES2026 `crates/ares-io/src/config/pao.rs` (PaoConfig::default),
# commit d9745854e. They are written only when a task in the group is selected and the
# field is absent, so explicit source values and command-line overrides win.
PAO_PROJECTION_DEFAULTS = MappingProxyType(
    {
        "pao_basis": "auto",
        "pao_threshold": 0.95,
        "pao_shift": "overlap",
        "pao_nspinor": 1,
    }
)
PAO_ACBN0_DEFAULTS = MappingProxyType(
    {
        "pao_acbn0_max_iter": 1,
        "pao_acbn0_tol": 0.0003674932217565499,
        "pao_acbn0_mixing": 1.0,
    }
)
PAO_EACBN0_DEFAULTS = MappingProxyType(
    {
        "pao_eacbn0_max_iter": 50,
        "pao_eacbn0_tol": 0.0003674932217565499,
        "pao_eacbn0_mixing": 1.0,
        "pao_eacbn0_v_cutoff": 0.0,
        "pao_eacbn0_v_init": 0.0003674932217565499,
    }
)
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


def apply_pao_model_defaults(
    pao: dict[str, Any],
    *,
    intent: str | None = None,
) -> None:
    """Fill missing common PAO model parameters for projection/U/V inputs."""

    if intent not in {"projection", "uv"}:
        return
    for key, value in PAO_PROJECTION_DEFAULTS.items():
        if key not in pao:
            pao[key] = copy.deepcopy(value)
    if intent != "uv":
        return
    if pao.get("pao_acbn0") is True:
        for key, value in PAO_ACBN0_DEFAULTS.items():
            if key not in pao:
                pao[key] = copy.deepcopy(value)
    if pao.get("pao_eacbn0") is True:
        for key, value in PAO_EACBN0_DEFAULTS.items():
            if key not in pao:
                pao[key] = copy.deepcopy(value)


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
    "pao_emissivity, pao_conductivity, pao_transport, pao_band_occ, pao_pbands, "
    "pao_effective_mass, pao_fermi_surface, pao_density, pao_ipr, pao_doping, "
    "pao_wavefunction, pao_kappa, pao_hall, pao_mobility, pao_hrs_full_fft or pao_sparse"
)


def pao_has_property_tasks(pao: Mapping[str, Any]) -> bool:
    """Return whether the PAO table requests at least one post-processing pass."""

    return any(pao.get(key) is True for key in _PAO_PROPERTY_BOOLEANS) or any(
        key in pao for key in _PAO_PROPERTY_KEYS
    )


def _pao_nonzero(value: Any) -> bool:
    if value is None:
        return False
    try:
        return float(value) != 0.0
    except (TypeError, ValueError):
        return bool(value)


def _pao_array_has_nonzero(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, Mapping):
        return bool(value)
    try:
        return any(_pao_nonzero(item) for item in value)
    except TypeError:
        return _pao_nonzero(value)


def _pao_active_model_transforms(pao: Mapping[str, Any]) -> list[str]:
    active: list[str] = []
    for key in ("pao_external", "pao_adhoc_soc", "pao_j_to_lm", "pao_symmetrize"):
        if bool(pao.get(key, False)):
            active.append(key)
    for key in ("pao_lambda_p_ev", "pao_lambda_d_ev", "pao_soc_theta", "pao_soc_phi"):
        if _pao_nonzero(pao.get(key)):
            active.append(key)
    for key in ("pao_efield", "pao_bfield"):
        if _pao_array_has_nonzero(pao.get(key)):
            active.append(key)
    if _pao_array_has_nonzero(pao.get("pao_external_hubbard_u")):
        active.append("pao_external_hubbard_u")
    doubling = pao.get("pao_doubling")
    if doubling is not None and list(doubling) != [1, 1, 1]:
        active.append("pao_doubling")
    cut = pao.get("pao_cut")
    if cut is not None and any(bool(item) for item in cut):
        active.append("pao_cut")
    return active


def _pao_sparse_is_on(pao: Mapping[str, Any]) -> bool:
    return pao.get("pao_sparse", "off") not in (None, "off", "none", 0, False)


def _pao_standalone_fields(pao: Mapping[str, Any]) -> list[str]:
    active: list[str] = []
    if _pao_sparse_is_on(pao):
        active.append("pao_sparse")
    active.extend(_pao_active_model_transforms(pao))
    if pao.get("pao_adaptive") is True:
        active.append("pao_adaptive")
    if pao.get("pao_position_dipoles") is True:
        active.append("pao_position_dipoles")
    return active


def _pao_has_files_mode_work(pao: Mapping[str, Any]) -> bool:
    return (
        pao_has_property_tasks(pao)
        or bool(_pao_active_model_transforms(pao))
        or _pao_sparse_is_on(pao)
    )


def reject_removed_pao_keys(pao: Any) -> None:
    """Reject ARES2026-removed PAO input keys before generating output."""

    if not isinstance(pao, Mapping):
        return
    removed = sorted({_PAO_REMOVED_SPELLINGS[key] for key in pao if key in _PAO_REMOVED_SPELLINGS})
    if removed:
        raise InputError(
            "PAO input contains removed ARES2026 key(s): " + ", ".join(removed),
            hint=(
                "remove pao_mode/pao_output; the PAO phase is selected by the entry "
                "and all PAO outputs go to control.outdir"
            ),
        )


def validate_pao_model_intent(pao: Mapping[str, Any], intent: str) -> None:
    """Validate the projection or U/V-solve intent of a PAO model input."""

    if intent not in {"projection", "uv"}:
        raise InputError(f"unsupported PAO model intent {intent!r}")
    reject_removed_pao_keys(pao)
    if pao_has_property_tasks(pao):
        raise InputError(
            "PAO projection and U/V inputs cannot contain property tasks or "
            "standalone post-processing",
            hint="move pao_hk/pao_dos/pao_optics/... or pao_hrs_full_fft to pao properties",
        )
    standalone = _pao_standalone_fields(pao)
    if standalone:
        raise InputError(
            "PAO projection and U/V inputs cannot contain standalone post-processing: "
            + ", ".join(standalone),
            hint=(
                "use ares-pao for files work, pao_sparse, model transforms, "
                "pao_adaptive or pao_position_dipoles"
            ),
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


def is_minimal_pao_input(document: Mapping[str, Any]) -> bool:
    """Return whether an input is a minimal ares-pao layer over a run snapshot.

    ARES2026 layers a PAO entry on ``<outdir>/<prefix>.input.toml`` when the
    entry names ``prefix`` and ``outdir`` and carries neither a structure nor a
    species block.
    """

    control = document.get("control")
    if not isinstance(control, Mapping):
        return False
    return (
        "prefix" in control
        and "outdir" in control
        and "structure" not in control
        and "species" not in document
    )


def check_pao_model_source(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and return the PAO table of an input that can assemble a model."""

    control = document.get("control")
    calculation = "scf"
    if isinstance(control, Mapping):
        calculation = control.get("calculation", "scf")
    if not isinstance(calculation, str):
        raise InputError("PAO model source calculation must be a canonical task name")
    pao = document.get("pao")
    reject_removed_pao_keys(pao)
    if pao is not None and not isinstance(pao, Mapping):
        raise InputError("PAO model input [PAO] must be a table")
    if not isinstance(pao, Mapping):
        if calculation == "pao":
            return {}
        raise InputError(
            "PAO properties require an input with a PAO assembly model",
            hint="use pao projection, or pass an input with [PAO] and an electronic task",
        )
    if pao_has_property_tasks(pao) or _pao_standalone_fields(pao):
        raise InputError(
            "PAO property input requires an assembly source",
            hint="the source already requests ares-pao files work",
        )
    if calculation not in _PAO_ASSEMBLY_SOURCE_CALCULATIONS:
        raise InputError(
            f"source calculation {calculation!r} does not assemble a PAO model",
            hint="use a PAO entry or an electronic task that supports [PAO] assembly",
        )
    return dict(pao)


_PAO_ENERGY_GRID_KEYS = (
    "pao_dos_energy",
    "pao_optics_energy",
    "pao_transport_energy",
    "pao_conductivity_energy",
    "pao_doping_energy",
)
_PAO_POSITIVE_FLOAT_KEYS = (
    "pao_dos_delta",
    "pao_optics_eta_ev",
    "pao_optics_intrasmear_ev",
    "pao_optics_degauss_ev",
    "pao_temperature_k",
    "pao_tau_fs",
    "pao_conductivity_delta_ev",
)


def validate_pao_properties(
    pao: Mapping[str, Any],
    *,
    unknown_source: Mapping[str, Any] | None = None,
) -> None:
    """Validate PAO property parameter values and reject unknown overrides."""

    keys_to_check = pao if unknown_source is None else unknown_source
    unknown = vocabulary.unknown_fields({"pao": dict(keys_to_check)})
    if unknown:
        raise InputError(
            f"unknown PAO parameter(s): {', '.join(unknown)}",
            hint="use documented ARES PAO field names",
        )
    for key in _PAO_ENERGY_GRID_KEYS:
        if key not in pao:
            continue
        grid = pao[key]
        if not isinstance(grid, (list, tuple)) or len(grid) != 3:
            raise InputError(f"{key} must be a 3-element [emin, emax, npoints] list")
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in grid):
            raise InputError(f"{key} entries must be finite numbers")
        emin, emax, npts = float(grid[0]), float(grid[1]), float(grid[2])
        if not (math.isfinite(emin) and math.isfinite(emax) and math.isfinite(npts)):
            raise InputError(f"{key} entries must be finite numbers")
        if emin >= emax:
            raise InputError(f"{key} minimum ({emin}) must be less than maximum ({emax})")
        if npts < 2 or not npts.is_integer():
            raise InputError(f"{key} point count must be an integer >= 2, got {grid[2]!r}")
    for key in _PAO_POSITIVE_FLOAT_KEYS:
        if key not in pao:
            continue
        value = pao[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InputError(f"{key} must be a positive finite number")
        fval = float(value)
        if not math.isfinite(fval) or fval <= 0.0:
            raise InputError(f"{key} must be a positive finite number, got {value!r}")
    if "pao_topology_search" in pao:
        search = pao["pao_topology_search"]
        if (
            not isinstance(search, (list, tuple))
            or len(search) != 3
            or any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in search)
        ):
            raise InputError("pao_topology_search must be three positive integers")
    if "pao_jdos_smeartype" in pao:
        smear = pao["pao_jdos_smeartype"]
        if not isinstance(smear, str) or smear not in PAO_JDOS_SMEARTYPES:
            raise InputError(
                f"unsupported pao_jdos_smeartype: {smear!r}",
                hint=f"choose one of: {', '.join(PAO_JDOS_SMEARTYPES)}",
            )


def merge_pao_properties(
    source_pao: Mapping[str, Any],
    *,
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate the standalone ares-pao property table from a projection input."""

    reject_removed_pao_keys(source_pao)
    reject_removed_pao_keys(overrides)
    merged = dict(source_pao)
    for key in PAO_ASSEMBLY_KEYS | PAO_RUN_ONLY_KEYS:
        merged.pop(key, None)
    merged.update(overrides or {})
    if not _pao_has_files_mode_work(merged):
        raise InputError(
            "PAO properties input requires at least one property task, model transform, "
            "or pao_sparse",
            hint=f"enable one of: {_PROPERTY_MESSAGE}",
        )
    apply_pao_property_defaults(merged)
    validate_pao_properties(merged, unknown_source=overrides or {})
    return merged
