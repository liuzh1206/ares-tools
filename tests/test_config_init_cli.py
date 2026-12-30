"""CLI tests for config init."""

from __future__ import annotations

from pathlib import Path

import pytest
import toml

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, EXIT_USAGE

KPOINTS = Path(__file__).parent / "fixtures" / "kpoints" / "gamma.toml"


def _write_cell(path: Path) -> Path:
    path.write_text(
        "\n".join(
            [
                "title",
                "1.0",
                "5 0 0",
                "0 5 0",
                "0 0 5",
                "Si O",
                "2 2",
                "Direct",
                "0 0 0",
                "0.25 0.25 0.25",
                "0.5 0.5 0.5",
                "0.75 0.75 0.75",
            ]
        ),
        encoding="utf-8",
    )
    return path


def _base_args(structure: Path) -> list[str]:
    return [
        "config",
        "init",
        "--task",
        "scf",
        "--structure",
        str(structure),
        "--kpoints",
        str(KPOINTS),
        "--species",
        "Si:Si.UPF",
        "--species",
        "O:O.UPF",
        "--pseudo-dir",
        "pot",
    ]


def test_init_writes_task_named_default(tmp_path, monkeypatch, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    assert main(_base_args(structure)) == 0
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err == ""
    path = tmp_path / "scf.toml"
    assert path.is_file()
    parsed = toml.loads(path.read_text(encoding="utf-8"))
    assert parsed["CTRL"]["PREFIX"] == "Si2O2"
    assert parsed["CTRL"]["FORCES"] is True
    assert parsed["CTRL"]["STRESS"] is True
    assert parsed["SYS"] == {
        "ECUT": 0.0,
        "ERHO": 0.0,
        "NBND": 0,
        "OCC": 0,
        "SMEAR": 0,
        "DEGAUSS": 0.0,
    }
    assert parsed["SYMMET"] == {"SYMM": True}
    assert parsed["ELEC"] == {"CONV": 1.0e-6, "MAXSCF": 100, "BETA": 0.7}
    assert parsed["OUT"] == {
        "SAVEWFC": True,
        "SAVERHO": True,
        "SAVEEIG": True,
    }


def test_init_accepts_default_species_and_pseudo_dir(tmp_path, monkeypatch, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
                "--kpoints",
                str(KPOINTS),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err == ""
    parsed = toml.loads((tmp_path / "scf.toml").read_text(encoding="utf-8"))
    assert parsed["SPEC"] == [
        {"LABEL": "Si", "PSEUDO": "Si.upf"},
        {"LABEL": "O", "PSEUDO": "O.upf"},
    ]
    assert parsed["CTRL"]["PPDIR"] == "."


def test_init_defaults_structure_to_current_ares_cell(tmp_path, monkeypatch, capsys):
    _write_cell(tmp_path / "ares.cell")
    monkeypatch.chdir(tmp_path)

    assert main(["config", "init", "--task", "scf", "--kpoints", str(KPOINTS)]) == 0
    capsys.readouterr()

    parsed = toml.loads((tmp_path / "scf.toml").read_text(encoding="utf-8"))
    assert parsed["CTRL"]["STRUCT"] == "ares.cell"


def test_init_uses_final_cell_from_explicit_outdir(tmp_path, monkeypatch, capsys):
    outdir = tmp_path / "out"
    outdir.mkdir()
    _write_cell(outdir / "Si2.final.cell")
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--kpoints",
                str(KPOINTS),
                "--outdir",
                "out",
            ]
        )
        == 0
    )
    capsys.readouterr()

    parsed = toml.loads((tmp_path / "scf.toml").read_text(encoding="utf-8"))
    assert parsed["CTRL"]["STRUCT"] == "out/Si2.final.cell"
    assert parsed["CTRL"]["OUTDIR"] == "out"


def test_init_accepts_direct_kpoints_mode(tmp_path, monkeypatch, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
                "--kpoints",
                "automatic",
                "--grid",
                "2",
                "2",
                "2",
            ]
        )
        == 0
    )
    capsys.readouterr()

    parsed = toml.loads((tmp_path / "scf.toml").read_text(encoding="utf-8"))
    assert parsed["KPTS"] == {"KMODE": 1, "KGRID": [2, 2, 2]}


def test_init_direct_kpoints_options_require_mode(tmp_path, monkeypatch, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)
    kpoints = tmp_path / "kpoints.toml"
    kpoints.write_text("[KPTS]\nKMODE = 0\n", encoding="utf-8")

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
                "--kpoints",
                str(kpoints),
                "--grid",
                "2",
                "2",
                "2",
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()

    assert "--kpoints MODE" in captured.err


def test_md_prints_warning_and_writes_template(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    output = tmp_path / "md.toml"

    assert (
        main([*_base_args(structure)[:3], "md", *_base_args(structure)[4:], "-o", str(output)]) == 0
    )
    captured = capsys.readouterr()

    assert output.is_file()
    assert captured.out == ""
    assert "warning" in captured.err
    assert "md" in captured.err


@pytest.mark.parametrize("task", ["relax", "vc-relax", "md"])
def test_init_other_tasks_use_task_named_default(tmp_path, monkeypatch, capsys, task):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                task,
                "--structure",
                str(structure),
                "--kpoints",
                str(KPOINTS),
                "--species",
                "Si:Si.UPF",
                "--species",
                "O:O.UPF",
                "--pseudo-dir",
                "pot",
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert (tmp_path / f"{task}.toml").is_file()


def test_existing_output_requires_force(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    output = tmp_path / "ares.toml"
    output.write_text("old\n", encoding="utf-8")

    assert main([*_base_args(structure), "-o", str(output)]) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "already exists" in captured.err
    assert output.read_text(encoding="utf-8") == "old\n"

    assert main([*_base_args(structure), "-o", str(output), "--force"]) == 0
    capsys.readouterr()
    assert output.read_text(encoding="utf-8") != "old\n"


def test_dash_output_is_usage_error(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert main([*_base_args(structure), "-o", "-"]) == EXIT_USAGE
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "configuration output" in captured.err


def test_invalid_species_mapping_is_input_error(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert main([*_base_args(structure), "--species", "H:H.UPF"]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "not present in the structure" in captured.err
    assert not (tmp_path / "scf.toml").exists()


def test_lspinorb_without_spin_4_is_input_error(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert main([*_base_args(structure), "--lspinorb"]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "--lspinorb requires --nspin 4" in captured.err


def test_scan_without_libxc_is_input_error(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert main([*_base_args(structure), "--input-dft", "scan"]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "--xc-backend libxc" in captured.err


def test_d2_vdw_is_rejected_by_cli(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert main([*_base_args(structure), "--vdw-correction", "d2"]) == EXIT_USAGE
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "invalid choice" in captured.err


def test_advanced_init_options(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    v_pairs = tmp_path / "v.pairs"
    v_pairs.write_text("Si-3d Si-3d 1 2 0 0 0 0.1\n", encoding="utf-8")
    output = tmp_path / "advanced.toml"

    result = main(
        [
            *_base_args(structure),
            "--nspin",
            "4",
            "--lspinorb",
            "--starting-magnetization",
            "Si:0.2",
            "--spin-angle",
            "O:45:90",
            "--input-dft",
            "428",
            "--xc-backend",
            "libxc",
            "--vdw-correction",
            "d3-bj",
            "--hubbard",
            "Si:3d:0.35:0.05",
            "--hubbard-atom",
            "1:p:0.1",
            "--dftu-formulation",
            "dudarev",
            "--dftu-projector",
            "ortho-atomic",
            "--v-pairs",
            str(v_pairs),
            "--ecut",
            "30",
            "--erho",
            "120",
            "--fft-grid",
            "24",
            "24",
            "24",
            "--prefix",
            "custom",
            "--outdir",
            "work",
            "--force",
            "-o",
            str(output),
        ]
    )
    captured = capsys.readouterr()

    assert result == 0
    assert captured.out == ""
    assert captured.err == ""
    parsed = toml.loads(output.read_text(encoding="utf-8"))
    assert parsed["CTRL"]["PREFIX"] == "custom"
    assert parsed["CTRL"]["OUTDIR"] == "work"
    assert parsed["SYS"]["NSPIN"] == 4
    assert parsed["SYS"]["LSPINORB"] is True
    assert parsed["SYS"]["DFT"] == 428
    assert parsed["SYS"]["XCBACK"] == 1
    assert parsed["SYS"]["VDWCORR"] == 4
    assert parsed["SYS"]["ECUT"] == 30.0
    assert parsed["SYS"]["ERHO"] == 120.0
    assert parsed["SYS"]["NR1"] == 24
    assert parsed["SPEC"][0]["MAG"] == 0.2
    assert parsed["SPEC"][1]["ANGLE1"] == 45.0
    assert parsed["SPEC"][1]["ANGLE2"] == 90.0
    assert parsed["ADV"]["DFTU"]["VPAIRS"] == "v.pairs"
    assert parsed["ADV"]["DFTU"]["UHUBB"][1]["ATOMS"] == [1]


def test_config_init_requires_task_and_kpoints(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
            ]
        )
        == EXIT_USAGE
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "--kpoints" in captured.err


def test_config_init_missing_kpoints_file_lists_modes(tmp_path, monkeypatch, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
                "--kpoints",
                "g",
            ]
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "valid k-point modes:" in captured.err
    for mode in ("gamma", "automatic", "spacing", "reduced", "explicit", "line"):
        assert mode in captured.err
    assert "--kpoints MODE" in captured.err


def test_config_init_refuses_to_overwrite_structure(tmp_path, capsys):
    structure = _write_cell(tmp_path / "si.cell")
    before = structure.read_bytes()

    assert main([*_base_args(structure), "-o", str(structure), "--force"]) == EXIT_IO
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "source structure" in captured.err
    assert structure.read_bytes() == before


def test_cli_vc_relax_cell_dofree(tmp_path):
    structure = _write_cell(tmp_path / "si.cell")
    output = tmp_path / "vc-relax.toml"
    args = [
        "config",
        "init",
        "--task",
        "vc-relax",
        "--structure",
        str(structure),
        "--kpoints",
        str(KPOINTS),
        "--species",
        "Si:Si.UPF",
        "--species",
        "O:O.UPF",
        "--pseudo-dir",
        "pot",
        "--cell-dofree",
        "2dxy",
        "-o",
        str(output),
    ]

    assert main(args) == 0
    parsed = toml.loads(output.read_text(encoding="utf-8"))
    assert parsed["LATT"]["CELLDOF"] == 10

    scf_output = tmp_path / "scf.toml"
    assert (
        main(
            [
                "config",
                "init",
                "--task",
                "scf",
                "--structure",
                str(structure),
                "--kpoints",
                str(KPOINTS),
                "--cell-dofree",
                "2dxy",
                "-o",
                str(scf_output),
            ]
        )
        == EXIT_INPUT
    )
    assert not scf_output.exists()
