"""Tests for input-derived post-processing result availability."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares.config import load
from ares_tools.ares.postprocess import (
    available_bands_kinds,
    available_dos_kinds,
    available_epc_kinds,
    available_optics_kinds,
    available_pao_kinds,
)

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF = FIXTURES / "scf_si_gamma" / "ares.toml"
BANDS = FIXTURES / "bands_si_gamma" / "ares.toml"
PDOS = FIXTURES / "pdos_si_gamma" / "ares.toml"


def _doc(
    calculation: str = "scf",
    *,
    output: dict[str, object] | None = None,
    pao: dict[str, object] | None = None,
    kpoints: dict[str, object] | None = None,
    disk_io: str | None = None,
) -> dict[str, object]:
    control: dict[str, object] = {"calculation": calculation}
    if disk_io is not None:
        control["disk_io"] = disk_io
    document: dict[str, object] = {"control": control}
    if output is not None:
        document["output"] = output
    if pao is not None:
        document["pao"] = pao
    if kpoints is not None:
        document["kpoints"] = kpoints
    return document


_LINE = {"mode": "line"}


def test_real_fixture_native_availability():
    scf = load(SCF)
    assert available_bands_kinds(scf) == ("eigen",)
    assert available_dos_kinds(scf) == ()
    assert available_optics_kinds(scf) == ()

    bands = load(BANDS)
    assert available_bands_kinds(bands) == ("bands", "eigen")
    assert available_dos_kinds(bands) == ()

    pdos = load(PDOS)
    assert available_bands_kinds(pdos) == ("eigen",)
    assert available_dos_kinds(pdos) == ("total", "pdos")
    assert available_optics_kinds(pdos) == ()


@pytest.mark.parametrize(
    ("calculation", "output", "expected"),
    [
        ("scf", None, ("eigen",)),
        ("bands", None, ("bands", "eigen")),
        ("nscf", None, ("eigen",)),
        ("nscf", {"save_bands": True}, ("bands", "eigen")),
        ("md", None, ()),
        ("optics", None, ()),
        ("optics", {"save_eigen": True}, ()),
        ("bands", {"save_bands": False}, ("eigen",)),
        ("bands", {"save_eigen": False}, ("bands",)),
        ("bands", {"save_bands": False, "save_eigen": False}, ()),
    ],
)
def test_native_bands_availability(calculation, output, expected):
    assert available_bands_kinds(_doc(calculation, output=output)) == expected


def test_native_bands_no_outputs_when_disk_io_none():
    assert available_bands_kinds(_doc("bands", disk_io="none")) == ()
    assert available_dos_kinds(_doc("dos", disk_io="none")) == ()
    assert available_optics_kinds(_doc("optics", disk_io="none")) == ()


@pytest.mark.parametrize(
    ("calculation", "output", "expected"),
    [
        ("scf", None, ()),
        ("bands", None, ()),
        ("dos", None, ("total", "pdos")),
        ("pdos", None, ("total", "pdos")),
        ("nscf", None, ()),
        ("nscf", {"save_dos": True}, ("total",)),
        ("nscf", {"save_dos": True, "save_proj": True}, ("total",)),
        ("dos", {"save_dos": False}, ("pdos",)),
        ("dos", {"save_proj": False}, ("total",)),
        ("dos", {"save_dos": False, "save_proj": False}, ()),
        ("pdos", {"save_dos": False, "save_proj": True}, ("pdos",)),
    ],
)
def test_native_dos_availability(calculation, output, expected):
    assert available_dos_kinds(_doc(calculation, output=output)) == expected


@pytest.mark.parametrize(
    ("calculation", "output", "expected"),
    [
        ("scf", None, ()),
        ("optics", None, ("optics",)),
        ("optics", {"save_optics": False}, ()),
        ("optics", {"save_optics": True}, ("optics",)),
    ],
)
def test_native_optics_availability(calculation, output, expected):
    assert available_optics_kinds(_doc(calculation, output=output)) == expected


def test_pao_bands_requires_line_kpoints_and_uses_output_flags():
    assert available_pao_kinds(_doc("pao", pao={"pao_bands": True})) == ()
    assert (
        available_pao_kinds(_doc("pao", pao={"pao_bands": True}, kpoints={"mode": "explicit"}))
        == ()
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_bands": True}, kpoints=_LINE)) == (
        "bands",
        "bands-eigen",
    )
    assert available_pao_kinds(
        _doc(
            "pao",
            pao={"pao_bands": True},
            kpoints=_LINE,
            output={"save_bands": False},
        )
    ) == ("bands-eigen",)
    assert available_pao_kinds(
        _doc(
            "pao",
            pao={"pao_bands": True},
            kpoints=_LINE,
            output={"save_eigen": False},
        )
    ) == ("bands",)
    assert (
        available_pao_kinds(
            _doc(
                "pao",
                pao={"pao_bands": True},
                kpoints=_LINE,
                output={"save_bands": False, "save_eigen": False},
            )
        )
        == ()
    )


def test_pao_dos_and_manifest_follow_save_flags():
    assert available_pao_kinds(_doc("pao", pao={"pao_dos": True})) == (
        "dos",
        "pdos",
        "pdos-manifest",
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_dos": True}, output={"save_dos": False})) == (
        "pdos",
        "pdos-manifest",
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_dos": True}, output={"save_proj": False})) == (
        "dos",
    )
    assert (
        available_pao_kinds(
            _doc(
                "pao",
                pao={"pao_dos": True},
                output={"save_dos": False, "save_proj": False},
            )
        )
        == ()
    )


def test_pao_optics_and_transport_families():
    assert available_pao_kinds(_doc("pao", pao={"pao_optics": True})) == (
        "eps",
        "sigma",
        "derived",
        "jdos",
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_emissivity": True})) == ()
    assert available_pao_kinds(_doc("pao", pao={"pao_optics": True, "pao_emissivity": True})) == (
        "eps",
        "sigma",
        "derived",
        "jdos",
        "emissivity",
        "emist",
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_conductivity": True})) == ("cond",)
    assert available_pao_kinds(_doc("pao", pao={"pao_transport": True})) == ("transport",)
    assert available_pao_kinds(_doc("pao", pao={"pao_kappa": True})) == ("sigma-dc",)
    assert available_pao_kinds(_doc("pao", pao={"pao_hall": True})) == (
        "sigma-dc",
        "hall",
        "nernst",
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_mobility": True})) == (
        "sigma-dc",
        "mobility",
    )


@pytest.mark.parametrize(
    ("pao", "expected"),
    [
        ({"pao_topology": True, "pao_topology_mode": "berry"}, ("berry",)),
        ({"pao_topology": True, "pao_topology_mode": "chern"}, ("chern",)),
        ({"pao_topology": True, "pao_topology_mode": "wilson"}, ("wilson",)),
        ({"pao_topology": True, "pao_topology_mode": "weyl"}, ("weyl",)),
        (
            {"pao_topology": True, "pao_topology_mode": "linear_response"},
            ("linresp",),
        ),
        (
            {"pao_topology": True, "pao_topology_mode": "spin_hall"},
            (),
        ),
        (
            {
                "pao_topology": True,
                "pao_topology_mode": "spin_hall",
                "pao_response_do_ac": True,
            },
            ("hall-ac",),
        ),
        (
            {"pao_topology": True, "pao_topology_mode": "berry_phase"},
            (),
        ),
        (
            {
                "pao_topology": True,
                "pao_topology_mode": "berry_phase",
                "pao_resta": True,
            },
            ("polarization",),
        ),
        ({"pao_topology": True, "pao_topology_mode": "z2"}, ()),
    ],
)
def test_pao_topology_modes(pao, expected):
    assert available_pao_kinds(_doc("pao", pao=pao)) == expected


def test_pao_only_registered_results_are_listed():
    assert (
        available_pao_kinds(
            _doc(
                "pao",
                pao={
                    "pao_effective_mass": True,
                    "pao_ipr": True,
                    "pao_density": True,
                    "pao_z2pack": True,
                },
            )
        )
        == ()
    )
    assert available_pao_kinds(_doc("pao", pao={"pao_pbands": "path.dat"})) == ("pbands",)
    assert available_pao_kinds(_doc("pao", pao={"pao_band_occ": True})) == ("bocc",)
    assert available_pao_kinds(_doc("pao", pao={"pao_dos": True}, disk_io="none")) == ()


def test_epc_phonon_availability_requires_postprocess():
    features = {
        "calcPhononThermal": "true",
        "calcPhononDos": "true",
        "calcPhononSpectrum": "true",
    }
    assert available_epc_kinds({"calcType": '"phonon"', "calcRun": '"preprocess"'}) == ()
    assert available_epc_kinds(
        {"calcType": '"phonon"', "calcRun": '"postprocess"', **features}
    ) == (
        "phonon-spectrum",
        "phonon-spectrum-connected",
        "phonon-dos",
        "phonon-dos-projected",
        "phonon-thermal",
    )


def test_epc_elph_availability():
    base = {"calcType": '"elph"', "calcRun": '"postprocess"'}
    assert available_epc_kinds({**base, "calcElphAlpha2F": "true"}) == ("alpha2f",)
    assert available_epc_kinds({**base, "calcElphLambda": "true"}) == (
        "total-lambda",
        "mode-coupling",
    )
    assert available_epc_kinds({**base, "calcElphPhononSelfEnergy": "true"}) == ("mode-coupling",)
    assert available_epc_kinds({**base, "calcElphElectronSelfEnergy": "true"}) == (
        "electron-self-energy",
    )
    assert available_epc_kinds(
        {**base, "calcElphAlpha2F": "true", "calcElphPhononSelfEnergy": "true"}
    ) == ("alpha2f", "mode-coupling")


def test_epc_superconductor_availability():
    assert available_epc_kinds({"calcType": '"superconductor"', "calcMethod": '"MAD"'}) == (
        "sc-mad",
    )
    assert available_epc_kinds({"calcType": '"superconductor"', "calcMethod": '"McMillan"'}) == (
        "sc-mcmillan",
    )
    assert available_epc_kinds({"calcType": '"superconductor"', "calcMethod": '"Eliashberg"'}) == (
        "sc-eliashberg",
        "sc-eliashberg-search",
        "sc-eliashberg-gap",
    )
    assert available_epc_kinds(
        {
            "calcType": '"superconductor"',
            "calcMethod": '"Eliashberg"',
            "scEliashbergTcSearch": "false",
        }
    ) == ("sc-eliashberg", "sc-eliashberg-gap")
    assert available_epc_kinds({"calcType": '"superconductor"'}) == ()


def test_epc_fixture_preprocess_input_has_no_results():
    from ares_tools.ares.epc import EpcInput

    input_file = EpcInput.load(
        Path(__file__).parent / "fixtures" / "epc" / "epc_phonon_preprocess.in"
    )
    assert available_epc_kinds(input_file) == ()
