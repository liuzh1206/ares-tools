"""PAO property parameter specifications."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ares_tools.ares import vocabulary
from ares_tools.ares.pao import PAO_JDOS_SMEARTYPES, PAO_PROPERTY_DEFAULTS

from .validators import (
    _doping_values,
    _finite_number,
    _float_pair,
    _int_pair,
    _int_triplet,
    _nonnegative_float,
    _positive_float,
    _positive_int,
    _validate_file,
    _window,
)


@dataclass(frozen=True)
class _PaoPropertyParameter:
    key: str
    flag: str
    label: str
    group: str
    kind: str
    prompt: str
    validator: Callable[[str], str] | None = None
    choices: tuple[str, ...] = ()


_PAO_PARAMETER_DEFAULTS: dict[str, object] = {}


for _defaults in PAO_PROPERTY_DEFAULTS.values():
    _PAO_PARAMETER_DEFAULTS.update(_defaults)


_PAO_TOPOLOGY_MODES = tuple(word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_mode"])


_PAO_TOPOLOGY_PLANES = tuple(
    word for _code, word in vocabulary.ENUM_TABLES["pao.pao_topology_plane"]
)


def _default_suffix(key: str) -> str:
    value = _PAO_PARAMETER_DEFAULTS.get(key)
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        text = " ".join(str(item) for item in value)
    else:
        text = str(value)
    return f" (ARES default: {text})"


def _pao_spec(
    key: str,
    flag: str,
    label: str,
    group: str,
    kind: str,
    prompt: str,
    *,
    validator: Callable[[str], str] | None = None,
    choices: tuple[str, ...] = (),
) -> _PaoPropertyParameter:
    return _PaoPropertyParameter(key, flag, label, group, kind, prompt, validator, choices)


_PAO_PROPERTY_PARAMETERS: tuple[_PaoPropertyParameter, ...] = (
    _pao_spec(
        "pao_adaptive",
        "--pao-adaptive",
        "adaptive broadening",
        "general",
        "bool",
        "Enable adaptive broadening? (ARES default: off)",
    ),
    _pao_spec(
        "pao_adaptive_alpha",
        "--pao-adaptive-alpha",
        "adaptive alpha",
        "general",
        "value",
        "Adaptive broadening alpha (positive; optional)",
        validator=_positive_float("adaptive alpha"),
    ),
    _pao_spec(
        "pao_adaptive_floor_ev",
        "--pao-adaptive-floor-ev",
        "adaptive floor",
        "general",
        "value",
        "Adaptive broadening floor (eV; >= 0; optional)",
        validator=_nonnegative_float("adaptive floor"),
    ),
    _pao_spec(
        "pao_temperature_k",
        "--pao-temperature-k",
        "temperature",
        "general",
        "value",
        "Temperature (K)" + _default_suffix("pao_temperature_k"),
        validator=_nonnegative_float("temperature"),
    ),
    _pao_spec(
        "pao_tau_fs",
        "--pao-tau-fs",
        "relaxation time",
        "general",
        "value",
        "Relaxation time tau (fs)" + _default_suffix("pao_tau_fs"),
        validator=_positive_float("tau"),
    ),
    _pao_spec(
        "pao_dos_grid",
        "--pao-dos-grid",
        "DOS grid",
        "dos",
        "multi",
        "DOS k-grid (NX NY NZ; optional; e.g. 4 4 4)",
        validator=_int_triplet("DOS k-grid", minimum=1),
    ),
    _pao_spec(
        "pao_dos_energy",
        "--pao-dos-energy",
        "DOS energy window",
        "dos",
        "multi",
        "DOS energy window (EMIN EMAX N; eV)" + _default_suffix("pao_dos_energy"),
        validator=_window("DOS energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_dos_delta",
        "--pao-dos-delta",
        "DOS broadening",
        "dos",
        "value",
        "DOS fixed broadening (eV)" + _default_suffix("pao_dos_delta"),
        validator=_positive_float("DOS broadening"),
    ),
    _pao_spec(
        "pao_optics_grid",
        "--pao-optics-grid",
        "optics grid",
        "optics",
        "multi",
        "Optics k-grid (NX NY NZ; optional; e.g. 4 4 4)",
        validator=_int_triplet("optics k-grid", minimum=1),
    ),
    _pao_spec(
        "pao_optics_energy",
        "--pao-optics-energy",
        "optics energy window",
        "optics",
        "multi",
        "Optics energy window (EMIN EMAX N; eV)" + _default_suffix("pao_optics_energy"),
        validator=_window("optics energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_optics_eta_ev",
        "--pao-optics-eta-ev",
        "optics eta",
        "optics",
        "value",
        "Optics eta broadening (eV)" + _default_suffix("pao_optics_eta_ev"),
        validator=_positive_float("optics eta"),
    ),
    _pao_spec(
        "pao_optics_intrasmear_ev",
        "--pao-optics-intrasmear-ev",
        "optics intrasmear",
        "optics",
        "value",
        "Optics intraband smearing (eV)" + _default_suffix("pao_optics_intrasmear_ev"),
        validator=_positive_float("optics intrasmear"),
    ),
    _pao_spec(
        "pao_optics_degauss_ev",
        "--pao-optics-degauss-ev",
        "optics degauss",
        "optics",
        "value",
        "Optics Gaussian degauss (eV)" + _default_suffix("pao_optics_degauss_ev"),
        validator=_positive_float("optics degauss"),
    ),
    _pao_spec(
        "pao_jdos_smeartype",
        "--pao-jdos-smeartype",
        "JDOS smearing kernel",
        "optics",
        "choice",
        "JDOS smearing kernel" + _default_suffix("pao_jdos_smeartype"),
        choices=PAO_JDOS_SMEARTYPES,
    ),
    _pao_spec(
        "pao_transport_t",
        "--pao-transport-t",
        "transport temperature scan",
        "transport",
        "multi",
        "Transport temperature scan (LOW HIGH N; optional; LOW > 0)",
        validator=_window(
            "transport temperature scan", minimum_count=1, strict_order=False, positive_low=True
        ),
    ),
    _pao_spec(
        "pao_transport_mu",
        "--pao-transport-mu",
        "transport chemical-potential scan",
        "transport",
        "multi",
        "Transport chemical-potential scan (LOW HIGH N; optional)",
        validator=_window("transport chemical-potential scan", minimum_count=1, strict_order=False),
    ),
    _pao_spec(
        "pao_transport_energy",
        "--pao-transport-energy",
        "transport energy window",
        "transport",
        "multi",
        "Transport energy window (EMIN EMAX N; eV)" + _default_suffix("pao_transport_energy"),
        validator=_window("transport energy window", minimum_count=1, strict_order=False),
    ),
    _pao_spec(
        "pao_topology_mode",
        "--pao-topology-mode",
        "topology mode",
        "topology",
        "choice",
        "Topology mode" + _default_suffix("pao_topology_mode"),
        choices=_PAO_TOPOLOGY_MODES,
    ),
    _pao_spec(
        "pao_topology_plane",
        "--pao-topology-plane",
        "topology plane",
        "topology",
        "choice",
        "Topology plane" + _default_suffix("pao_topology_plane"),
        choices=_PAO_TOPOLOGY_PLANES,
    ),
    _pao_spec(
        "pao_topology_grid",
        "--pao-topology-grid",
        "topology grid",
        "topology",
        "multi",
        "Topology sampling grid (N1 N2; optional)",
        validator=_int_pair("topology grid", minimum=1),
    ),
    _pao_spec(
        "pao_topology_path",
        "--pao-topology-path",
        "topology path file",
        "topology",
        "value",
        "Topology path file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_topology_search",
        "--pao-topology-search",
        "topology search box",
        "topology",
        "multi",
        "Weyl search box (N1 N2 N3)" + _default_suffix("pao_topology_search"),
        validator=_int_triplet("topology search box", minimum=1),
    ),
    _pao_spec(
        "pao_topology_nocc",
        "--pao-topology-nocc",
        "topology occupation override",
        "topology",
        "value",
        "Occupation override (positive integer; optional)",
        validator=_positive_int("occupation override"),
    ),
    _pao_spec(
        "pao_topology_k3",
        "--pao-topology-k3",
        "topology k3",
        "topology",
        "value",
        "Topology plane k3 (crystal coordinate)" + _default_suffix("pao_topology_k3"),
        validator=_finite_number("topology k3"),
    ),
    _pao_spec(
        "pao_conductivity_energy",
        "--pao-conductivity-energy",
        "conductivity energy window",
        "conductivity",
        "multi",
        "Conductivity energy window (EMIN EMAX N; eV)" + _default_suffix("pao_conductivity_energy"),
        validator=_window("conductivity energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_conductivity_delta_ev",
        "--pao-conductivity-delta-ev",
        "conductivity broadening",
        "conductivity",
        "value",
        "Conductivity broadening (eV)" + _default_suffix("pao_conductivity_delta_ev"),
        validator=_positive_float("conductivity broadening"),
    ),
    _pao_spec(
        "pao_fermi_surface",
        "--pao-fermi-surface",
        "Fermi-surface window",
        "other",
        "multi",
        "Fermi-surface window (DOWN UP; eV; optional)",
        validator=_float_pair("Fermi-surface window", increasing=True),
    ),
    _pao_spec(
        "pao_doping",
        "--pao-doping",
        "doping concentrations",
        "other",
        "multi",
        "Doping concentrations (cm^-3; one or more; e.g. 1e19 -1e19)",
        validator=_doping_values("doping concentrations"),
    ),
    _pao_spec(
        "pao_doping_energy",
        "--pao-doping-energy",
        "doping energy window",
        "other",
        "multi",
        "Doping energy window (EMIN EMAX N; eV)" + _default_suffix("pao_doping_energy"),
        validator=_window("doping energy window", minimum_count=2, strict_order=True),
    ),
    _pao_spec(
        "pao_pbands",
        "--pao-pbands",
        "pbands path file",
        "other",
        "value",
        "pbands path file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_wavefunction",
        "--pao-wavefunction",
        "wavefunction file",
        "other",
        "value",
        "Wavefunction file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_atomic_proj",
        "--pao-atomic-proj",
        "atomic projection file",
        "other",
        "value",
        "Atomic projection file (optional)",
        validator=_validate_file,
    ),
    _pao_spec(
        "pao_scattering",
        "--pao-scattering",
        "scattering file",
        "other",
        "value",
        "Scattering JSON file (optional)",
        validator=_validate_file,
    ),
)


def _pao_parameter_argv(parameters: dict[str, str]) -> list[str]:
    args: list[str] = []
    for spec in _PAO_PROPERTY_PARAMETERS:
        value = parameters.get(spec.key)
        if value is None:
            continue
        if spec.kind == "bool":
            args.append(spec.flag)
        elif spec.kind == "multi":
            args += [spec.flag, *value.split()]
        else:
            args += [spec.flag, value]
    return args
