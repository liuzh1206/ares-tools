"""Tests for ARES input-state parsing and PAO snapshot layering."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares.input_state import (
    effective_input_document,
    load_input_state,
    merge_snapshot,
)
from ares_tools.ares.postprocess import (
    available_bands_kinds,
    available_dos_kinds,
    available_pao_kinds,
)
from ares_tools.core.errors import InputError

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF = FIXTURES / "scf_si_gamma" / "ares.toml"
BANDS = FIXTURES / "bands_o2_spin" / "ares.toml"
PDOS = FIXTURES / "pdos_si_gamma" / "ares.toml"

_LINE_KPOINTS = (
    '[kpoints]\nmode = "line"\nnpoints = 4\npath = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n'
)


def _write_minimal(tmp_path: Path, *, output: str = "") -> tuple[Path, Path]:
    outdir = tmp_path / "run" / "out"
    outdir.mkdir(parents=True)
    snapshot = outdir / "si.input.toml"
    snapshot.write_text(
        "[control]\n"
        'calculation = "pao"\n'
        'prefix = "si"\n'
        'outdir = "out"\n'
        'structure = "POSCAR"\n'
        "[output]\n"
        "save_bands = false\n"
        "save_eigen = true\n"
        "save_dos = false\n"
        "save_proj = true\n"
        "[pao]\n"
        "pao_optics = true\n" + _LINE_KPOINTS,
        encoding="utf-8",
    )
    minimal = tmp_path / "run" / "properties.toml"
    minimal.write_text(
        "[control]\n"
        'prefix = "si"\n'
        'outdir = "out"\n' + output + "[pao]\n"
        "pao_bands = true\n"
        "pao_dos = true\n",
        encoding="utf-8",
    )
    return minimal, snapshot


def test_load_input_state_reads_calculation_state():
    scf = load_input_state(SCF)
    assert scf.calculation == "scf"
    assert scf.calculation_present is False
    assert scf.prefix == "ares"
    assert scf.outdir == "./"
    assert scf.outdir_path == SCF.parent.resolve()
    assert scf.kpoints is not None
    assert scf.kpoints["mode"] == "gamma"
    assert scf.nbnd == 8
    assert scf.nspin == 1
    assert scf.lspinorb is False
    assert scf.output == {}
    assert scf.pao == {}
    assert scf.minimal_pao is False
    assert scf.snapshot_path == SCF.parent.resolve() / "ares.input.toml"

    bands = load_input_state(BANDS)
    assert bands.calculation == "bands"
    assert bands.calculation_present is True
    assert bands.kpoints is not None
    assert bands.kpoints["mode"] == "line"
    assert bands.nspin == 2
    assert bands.nbnd == 12

    pdos = load_input_state(PDOS)
    assert pdos.calculation == "pdos"
    assert pdos.nspin == 1


def test_minimal_pao_state_reads_snapshot_context(tmp_path):
    minimal, snapshot = _write_minimal(tmp_path)

    state = load_input_state(minimal)
    assert state.minimal_pao is True
    assert state.calculation_present is False
    assert state.prefix == "si"
    assert state.outdir == "out"
    assert state.snapshot_path == snapshot.resolve()
    assert state.pao == {"pao_bands": True, "pao_dos": True}

    effective = effective_input_document(state)
    assert effective["control"]["prefix"] == "si"
    assert effective["control"]["outdir"] == "out"
    assert effective["control"]["calculation"] == "pao"
    assert effective["control"]["structure"] == "POSCAR"
    assert effective["output"] == {
        "save_bands": False,
        "save_eigen": True,
        "save_dos": False,
        "save_proj": True,
    }
    assert effective["kpoints"]["mode"] == "line"
    # The input [pao] replaces the snapshot [pao] table.
    assert effective["pao"] == {"pao_bands": True, "pao_dos": True}

    assert available_bands_kinds(effective) == ("eigen",)
    assert available_dos_kinds(effective) == ()
    assert available_pao_kinds(effective) == (
        "bands-eigen",
        "pdos",
        "pdos-manifest",
    )


def test_minimal_pao_input_output_overrides_snapshot(tmp_path):
    minimal, _snapshot = _write_minimal(
        tmp_path,
        output="[output]\nsave_eigen = false\n",
    )

    state = load_input_state(minimal)
    effective = effective_input_document(state)

    assert effective["output"]["save_eigen"] is False
    assert effective["output"]["save_proj"] is True
    assert available_pao_kinds(effective) == ("pdos", "pdos-manifest")


def test_minimal_pao_without_snapshot_uses_input_only(tmp_path):
    outdir = tmp_path / "run" / "out"
    outdir.mkdir(parents=True)
    minimal = tmp_path / "run" / "properties.toml"
    minimal.write_text(
        '[control]\nprefix = "si"\noutdir = "out"\n[pao]\npao_bands = true\npao_dos = true\n',
        encoding="utf-8",
    )

    state = load_input_state(minimal)
    effective = effective_input_document(state)

    assert effective is state.document
    # Without a snapshot there is no line k-point path and no [output].
    assert available_pao_kinds(effective) == (
        "dos",
        "pdos",
        "pdos-manifest",
    )


def test_minimal_pao_invalid_snapshot_fails(tmp_path):
    minimal, snapshot = _write_minimal(tmp_path)
    snapshot.write_text("[control\n", encoding="utf-8")

    state = load_input_state(minimal)

    with pytest.raises(InputError):
        effective_input_document(state)


def test_merge_snapshot_replaces_pao_and_kpoints_but_merges_output():
    snapshot = {
        "control": {"prefix": "si", "outdir": "out", "disk_io": "low"},
        "output": {"save_eigen": True, "save_dos": False},
        "pao": {"pao_bands": True, "pao_dos": True},
        "kpoints": {"mode": "gamma"},
        "system": {"nspin": 2},
    }
    layer = {
        "control": {"prefix": "si", "outdir": "out"},
        "output": {"save_dos": True},
        "pao": {"pao_optics": True},
        "kpoints": {"mode": "line"},
    }

    merged = merge_snapshot(snapshot, layer)

    assert merged["control"]["disk_io"] == "low"
    assert merged["output"] == {"save_eigen": True, "save_dos": True}
    assert merged["pao"] == {"pao_optics": True}
    assert merged["kpoints"] == {"mode": "line"}
    assert merged["system"] == {"nspin": 2}


def test_input_state_rejects_invalid_prefix(tmp_path):
    source = tmp_path / "bad.toml"
    source.write_text('[control]\nprefix = 1\noutdir = "out"\n', encoding="utf-8")

    with pytest.raises(InputError, match="prefix"):
        load_input_state(source)
