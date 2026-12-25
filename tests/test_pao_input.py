"""Tests for main-program PAO projection and ACBN0/EACBN0 input generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, FileIOError, InputError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


def _source(tmp_path: Path, *, text: str | None = None) -> Path:
    path = tmp_path / "source.toml"
    path.write_text(
        text if text is not None else SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8"
    )
    return path


def _kpoints(tmp_path: Path) -> Path:
    path = tmp_path / "kpoints.toml"
    path.write_text(
        '[KPTS]\nKMODE = 4\nNKPTS = 4\nKWKPATH = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n',
        encoding="utf-8",
    )
    return path


def _build(tmp_path: Path, *, source: Path | None = None, task: str = "pao", **overrides):
    options = {
        "source_path": source or SCF_INPUT,
        "task": task,
        "output_path": tmp_path / "derived.toml",
    }
    options.update(overrides)
    return config.build_derived_config(**options)


def test_pao_target_from_scf_defaults(tmp_path):
    document, _notices = _build(tmp_path)

    assert document["CTRL"]["CALC"] == 10
    assert document["CTRL"]["POTSRC"] == 2
    assert document["PAO"] == {"PAOMOD": 1}
    assert "OUT" not in document


def test_pao_target_options_and_u_v(tmp_path):
    restart = tmp_path / "restart"
    options = {
        "pao_basis": "upf",
        "pao_threshold": 0.5,
        "pao_shift": "projector",
        "pao_nspinor": 2,
        "pao_interp": True,
        "pao_acbn0": True,
        "pao_acbn0_max_iter": 10,
        "pao_acbn0_restart": "save",
        "pao_acbn0_restart_dir": str(restart),
        "pao_eacbn0": True,
        "pao_eacbn0_v_cutoff": 2.6,
        "pao_eacbn0_max_iter": 15,
        "pao_hubbard_card": True,
    }
    document, _notices = _build(tmp_path, pao_options=options)

    assert document["PAO"] == {
        "PAOMOD": 1,
        "PAOBAS": 1,
        "PAOPTH": 0.5,
        "PAOSHF": 0,
        "PAONSP": 2,
        "PAOINT": True,
        "PAOACB": True,
        "PAOABI": 10,
        "PAORST": 1,
        "PAORDI": "restart",
        "PAOEAC": True,
        "PAOVCT": 2.6,
        "PAOEMI": 15,
        "PAOHCD": True,
    }


def test_pao_target_accepts_current_property_fragment(tmp_path):
    fragment = tmp_path / "pao-properties.toml"
    fragment.write_text("[PAO]\nPAOHK = true\n", encoding="utf-8")

    document, _notices = _build(
        tmp_path,
        pao_fragment_path=fragment,
        pao_options={"pao_interp": True},
    )

    assert document["PAO"]["PAOMOD"] == 1
    assert document["PAO"]["PAOHK"] is True
    assert document["PAO"]["PAOINT"] is True


def test_pao_target_property_fragment_requires_interp(tmp_path):
    fragment = tmp_path / "pao-properties.toml"
    fragment.write_text("[PAO]\nPAODOS = true\n", encoding="utf-8")

    with pytest.raises(InputError, match="requires pao_interp"):
        _build(tmp_path, pao_fragment_path=fragment)


def test_pao_dependencies_and_ranges(tmp_path):
    with pytest.raises(InputError, match="pao_acbn0=true"):
        _build(tmp_path, pao_options={"pao_eacbn0": True, "pao_eacbn0_v_cutoff": 2.6})
    with pytest.raises(InputError, match="pao_eacbn0_v_cutoff"):
        _build(tmp_path, pao_options={"pao_acbn0": True, "pao_eacbn0": True})
    with pytest.raises(InputError, match="requires pao_acbn0=true"):
        _build(tmp_path, pao_options={"pao_acbn0_max_iter": 2})
    with pytest.raises(InputError, match="requires pao_eacbn0=true"):
        _build(tmp_path, pao_options={"pao_eacbn0_max_iter": 2})
    with pytest.raises(InputError, match="requires pao_acbn0_restart_dir"):
        _build(tmp_path, pao_options={"pao_acbn0": True, "pao_acbn0_restart": "save"})
    with pytest.raises(InputError, match="requires save or load"):
        _build(tmp_path, pao_options={"pao_acbn0": True, "pao_acbn0_restart_dir": "restart"})
    with pytest.raises(InputError, match="pao_nspinor"):
        _build(tmp_path, pao_options={"pao_nspinor": 3})
    with pytest.raises(InputError, match="pao_threshold"):
        _build(tmp_path, pao_options={"pao_threshold": 1.5})


def test_pao_restart_load_sets_eacbn0_iteration_limit(tmp_path):
    restart = tmp_path / "restart"
    document, _notices = _build(
        tmp_path,
        pao_options={
            "pao_acbn0": True,
            "pao_eacbn0": True,
            "pao_eacbn0_v_cutoff": 2.6,
            "pao_acbn0_restart": "load",
            "pao_acbn0_restart_dir": str(restart),
        },
    )

    assert document["PAO"]["PAOEMI"] == 1
    assert document["PAO"]["PAORST"] == 2


def test_pao_pairs_path_is_rebased_and_checked(tmp_path):
    pairs = tmp_path / "pairs.dat"
    pairs.write_text("pairs\n", encoding="utf-8")
    document, _notices = _build(
        tmp_path,
        pao_options={
            "pao_acbn0": True,
            "pao_eacbn0": True,
            "pao_eacbn0_pairs": str(pairs),
        },
    )
    assert document["PAO"]["PAOVPR"] == "pairs.dat"

    with pytest.raises(FileIOError, match="does not exist"):
        _build(
            tmp_path,
            pao_options={
                "pao_acbn0": True,
                "pao_eacbn0": True,
                "pao_eacbn0_pairs": str(tmp_path / "missing.dat"),
            },
        )


def test_cli_pao_target_accepts_property_fragment(tmp_path):
    fragment = tmp_path / "pao-properties.toml"
    fragment.write_text("[PAO]\nPAOHK = true\nPAODOS = true\n", encoding="utf-8")
    output = tmp_path / "pao.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(SCF_INPUT),
                "--task",
                "pao",
                "--pao-file",
                str(fragment),
                "--pao-interp",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_mode"] == "run"
    assert pao["pao_hk"] is True
    assert pao["pao_dos"] is True
    assert pao["pao_interp"] is True


def test_nscf_attach_pao(tmp_path):
    kpoints = _kpoints(tmp_path)
    document, _notices = _build(
        tmp_path,
        task="nscf",
        kpoints_path=kpoints,
        attach_pao=True,
        pao_options={"pao_interp": True},
    )

    assert document["CTRL"]["CALC"] == 1
    assert document["PAO"] == {"PAOINT": True, "PAOMOD": 1}

    without, _notices = _build(tmp_path, task="nscf", kpoints_path=kpoints)
    assert "PAO" not in without

    implied, _notices = _build(
        tmp_path,
        task="nscf",
        kpoints_path=kpoints,
        pao_options={"pao_interp": True},
    )
    assert implied["PAO"]["PAOMOD"] == 1


def test_pao_rejects_wrong_tasks_and_kpoints_override(tmp_path):
    with pytest.raises(InputError, match="only valid with --task pao or --task nscf"):
        _build(tmp_path, task="scf", pao_options={"pao_interp": True})
    kpoints = _kpoints(tmp_path)
    with pytest.raises(InputError, match="not supported"):
        _build(tmp_path, task="pao", kpoints_path=kpoints)


def test_pao_rejects_non_scf_source(tmp_path):
    source = _source(
        tmp_path,
        text=SCF_INPUT.read_text(encoding="utf-8").replace(
            "[control]", "[control]\ncalculation = 5", 1
        ),
    )
    with pytest.raises(InputError, match="requires an SCF source"):
        _build(tmp_path, source=source)


def test_pao_rejects_disk_io_none_and_disabled_source_outputs(tmp_path):
    base = SCF_INPUT.read_text(encoding="utf-8")
    source = _source(tmp_path, text=base.replace("[control]", '[control]\ndisk_io = "none"', 1))
    with pytest.raises(InputError, match="disk_io"):
        _build(tmp_path, source=source)
    kpoints = _kpoints(tmp_path)
    with pytest.raises(InputError, match="disk_io"):
        _build(tmp_path, source=source, task="nscf", kpoints_path=kpoints, attach_pao=True)

    source = _source(tmp_path, text=base + "\n[OUT]\nsave_wfc = false\n")
    with pytest.raises(InputError, match="save wavefunctions"):
        _build(tmp_path, source=source)
    source = _source(tmp_path, text=base + "\n[OUT]\nsave_eigen = false\n")
    with pytest.raises(InputError, match="save eigenvalues"):
        _build(tmp_path, source=source)


def test_cli_pao_target_and_nscf_attach(tmp_path):
    source = _source(tmp_path)
    output = tmp_path / "pao.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "pao",
                "--pao-interp",
                "--pao-acbn0",
                "--pao-eacbn0",
                "--pao-eacbn0-v-cutoff",
                "2.6",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    parsed = config.load(output)
    assert parsed["control"]["calculation"] == "pao"
    assert parsed["pao"] == {
        "pao_mode": "run",
        "pao_interp": True,
        "pao_acbn0": True,
        "pao_eacbn0": True,
        "pao_eacbn0_v_cutoff": 2.6,
    }

    nscf_output = tmp_path / "nscf.toml"
    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "nscf",
                "--kpoints",
                str(_kpoints(tmp_path)),
                "--attach-pao",
                "-o",
                str(nscf_output),
            ]
        )
        == 0
    )
    nscf = config.load(nscf_output)
    assert nscf["control"]["calculation"] == "nscf"
    assert nscf["pao"] == {"pao_mode": "run"}

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "nscf",
                "--attach-pao",
                "-o",
                str(tmp_path / "bad.toml"),
            ]
        )
        == EXIT_INPUT
    )
