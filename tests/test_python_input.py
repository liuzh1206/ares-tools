"""Tests for the writable AresInput Python API."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools import AresInput, build_init_config, build_pao_config
from ares_tools.ares import config
from ares_tools.core.errors import FileIOError, InputError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
STRUCTURE = Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"


def _init(tmp_path: Path, **overrides: object) -> AresInput:
    options: dict[str, object] = {
        "task": "scf",
        "structure_path": STRUCTURE,
        "output_path": tmp_path / "scf.toml",
        "kpoints_fragment": {"mode": "gamma"},
        "prefix": "si",
    }
    options.update(overrides)
    return AresInput.from_init(**options)


def test_python_input_creates_missing_blocks(tmp_path):
    cfg = _init(tmp_path)
    assert "system" not in cfg.to_dict()

    cfg.set("SYS.ECUT", 60.0)
    cfg.set("SYS.DIPOLE.AXIS", "z")
    cfg.set("CTRL.STATS.TIMING", "detailed")
    cfg.set("PAO.PAODOS", True)

    assert cfg.get("SYS.ECUT") == 60.0
    assert cfg.get("SYS.DIPOLE.AXIS") == "z"
    assert cfg.get("CTRL.STATS.TIMING") == "detailed"
    assert cfg.get("PAO.PAODOS") is True

    document = cfg.to_dict()
    assert document["system"]["ecutwfc"] == 60.0
    assert document["system"]["dipole"]["axis"] == "z"
    assert document["control"]["statistics"]["timing"] == "detailed"
    assert document["pao"]["pao_dos"] is True

    raw = cfg.render()
    assert "ECUT = 60.0" in raw
    assert "[SYS.DIPOLE]" in raw
    assert "AXIS = 2" in raw
    assert "[CTRL.STATS]" in raw
    assert "TIMING = 3" in raw
    assert "[PAO]" in raw
    assert "PAODOS = true" in raw
    assert "# task code:" in raw


def test_python_input_render_and_write_can_omit_comments(tmp_path):
    cfg = _init(tmp_path)
    assert "# task code:" in cfg.render()

    plain = cfg.render(comments=False)
    assert "CALC = 0" in plain
    assert "# task code:" not in plain

    output = tmp_path / "plain.toml"
    cfg.write(output, comments=False)
    assert output.read_text(encoding="utf-8") == plain


def test_python_input_from_document_roundtrip(tmp_path):
    emitted = build_init_config(
        task="scf",
        structure_path=STRUCTURE,
        output_path=tmp_path / "scf.toml",
        kpoints_fragment={"mode": "gamma"},
        prefix="si",
    )
    cfg = AresInput.from_document(emitted)

    assert cfg.to_ares_dict() == emitted
    assert cfg.get("CTRL.CALC") == "scf"
    assert cfg.get("KPTS.KMODE") == "gamma"


def test_python_input_normalizes_names_and_values(tmp_path):
    cfg = _init(tmp_path)
    cfg.set("kpoints.mode", "automatic")
    cfg.set("SYS.NSPIN", 2)
    cfg.set("OUT.SAVEWFC", 0)
    cfg.set("CTRL.CALC", 5)

    assert cfg.get("KPTS.KMODE") == "automatic"
    assert cfg.get("SYS.NSPIN") == 2
    assert cfg.get("OUT.SAVEWFC") is False
    assert cfg.get("CTRL.CALC") == "relax"
    raw = cfg.render()
    assert "KMODE = 1" in raw
    assert "NSPIN = 2" in raw
    assert "SAVEWFC = false" in raw
    assert "CALC = 5" in raw


def test_python_input_normalizes_whole_document(tmp_path):
    cfg = _init(tmp_path)
    cfg.set("SYS.XCBACK", "libxc")
    cfg.set("SYS.DFT", 402)

    assert cfg.get("SYS.XCBACK") == "libxc"
    assert cfg.get("SYS.DFT") == "b3lyp"
    assert "XCBACK = 1" in cfg.render()
    assert "DFT = 402" in cfg.render()

    with pytest.raises(InputError):
        cfg.set("SYS.XCBACK", "bogus")
    assert cfg.get("SYS.XCBACK") == "libxc"


def test_python_input_sets_table_array_entries(tmp_path):
    cfg = _init(tmp_path)
    cfg.set("SPEC[0].PSEUDO", "Si2.upf")
    cfg.append("SPEC", {"LABEL": "H", "PSEUDO": "H.upf"})
    cfg.set(("SPEC", 2, "PSEUDO"), "H2.upf")

    species = cfg.get("SPEC")
    assert species[0]["pseudo"] == "Si2.upf"
    assert species[2] == {"label": "H", "pseudo": "H2.upf"}

    cfg.remove("SPEC[2]")
    assert len(cfg.get("SPEC")) == 2
    with pytest.raises(InputError, match="does not exist"):
        cfg.remove("SPEC[9]")


def test_python_input_requires_existing_array_entries(tmp_path):
    cfg = _init(tmp_path)
    with pytest.raises(InputError, match="append"):
        cfg.set("SPEC[9].PSEUDO", "X.upf")

    empty = AresInput()
    with pytest.raises(InputError, match="append"):
        empty.set("SPEC[0].PSEUDO", "X.upf")


def test_python_input_rejects_unknown_names(tmp_path):
    cfg = _init(tmp_path)
    with pytest.raises(InputError, match="unknown ARES input name"):
        cfg.set("SYS.ECUTT", 1)

    cfg = AresInput.from_document({"CTRL": {"MYSTERY": 1}})
    assert cfg.unknown_fields() == ["control.MYSTERY"]
    assert any(issue.code == "unknown_field" for issue in cfg.validate().warnings)
    assert "MYSTERY = 1" in cfg.render()
    with pytest.raises(InputError, match="unknown ARES input name"):
        cfg.set("CTRL.MYSTERY", 2)


def test_python_input_get_defaults_and_missing_paths(tmp_path):
    cfg = _init(tmp_path)
    assert cfg.get("SYS.DIPOLE.CENTER", "fallback") == "fallback"
    assert cfg.get("CTRL.CALC") == "scf"
    with pytest.raises(InputError, match="does not exist"):
        cfg.remove("SYS.DIPOLE.CENTER")


def test_python_input_write_and_validate(tmp_path):
    output = tmp_path / "scf.toml"
    cfg = _init(tmp_path, output_path=output)
    cfg.set("SYS.ECUT", 60.0)
    assert cfg.write(output) == output
    assert output.is_file()

    loaded = AresInput.load(output)
    assert loaded.get("SYS.ECUT") == 60.0
    assert loaded.get("CTRL.CALC") == "scf"

    with pytest.raises(FileIOError):
        cfg.write(output)
    cfg.write(output, force=True)

    cfg.set("SYS.NSPIN", 3)
    bad = tmp_path / "bad.toml"
    assert not cfg.validate().ok
    with pytest.raises(InputError, match="input validation failed"):
        cfg.write(bad)
    assert not bad.exists()
    cfg.write(bad, validate=False)
    assert bad.exists()


def test_python_input_template_notices_and_pao_properties(tmp_path):
    derived = AresInput.from_derived(
        source_path=SCF_INPUT,
        task="dos",
        output_path=tmp_path / "dos.toml",
    )
    assert any("no --nbnd specified" in notice for notice in derived.notices)
    assert derived.get("CTRL.CALC") == "dos"
    derived.set("SYS.NBND", 12)
    assert derived.get("SYS.NBND") == 12

    projection_path = tmp_path / "projection.toml"
    projection = AresInput.from_derived(
        source_path=SCF_INPUT,
        task="pao",
        output_path=projection_path,
        pao_options={"pao_basis": "upf", "pao_interp": True},
        pao_intent="projection",
    )
    projection.write(projection_path)

    built_path = tmp_path / "built-properties.toml"
    document, notices = build_pao_config(
        source_path=projection_path,
        output_path=built_path,
        overrides={"pao_dos": True},
    )
    assert not built_path.exists()
    assert document["PAO"]["PAODOS"] is True
    assert notices

    properties = AresInput.from_pao_properties(
        source_path=projection_path,
        output_path=tmp_path / "properties.toml",
        overrides={"pao_dos": True},
    )
    assert properties.get("PAO.PAODOS") is True
    assert properties.notices
    assert properties.validate().ok


def test_python_input_copy_is_independent(tmp_path):
    cfg = _init(tmp_path)
    clone = cfg.copy()
    clone.set("SYS.ECUT", 70.0)
    assert cfg.get("SYS.ECUT", "missing") == "missing"
    assert clone.get("SYS.ECUT") == 70.0


def test_check_config_document_matches_file_check(tmp_path):
    output = tmp_path / "scf.toml"
    cfg = _init(tmp_path, output_path=output)
    cfg.write(output)
    assert config.check_config(output).ok == cfg.validate().ok
