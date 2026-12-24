"""CLI tests for config derive."""

from __future__ import annotations

from pathlib import Path

import toml

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, EXIT_USAGE

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


def _scf_text(*, calculation: int | None = None) -> str:
    text = SCF_INPUT.read_text(encoding="utf-8")
    if calculation is not None:
        text = text.replace("[control]", f"[control]\ncalculation = {calculation}", 1)
    return text


def _kpoints(tmp_path: Path) -> Path:
    path = tmp_path / "kpoints.toml"
    path.write_text(
        '[KPTS]\nKMODE = 4\nNKPTS = 4\nKWKPATH = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n',
        encoding="utf-8",
    )
    return path


def test_cli_defaults_to_scf_toml_and_task_named_output(tmp_path, monkeypatch, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert main(["config", "derive", "--task", "relax"]) == 0
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err == ""
    output = tmp_path / "relax.toml"
    assert output.is_file()
    assert toml.loads(output.read_text(encoding="utf-8"))["CTRL"]["CALC"] == 5


def test_cli_default_input_falls_back_to_ares_toml(tmp_path, monkeypatch):
    (tmp_path / "ares.toml").write_text(_scf_text(), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert main(["config", "derive", "--task", "relax"]) == 0

    assert (tmp_path / "relax.toml").is_file()


def test_cli_missing_default_input_is_io_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["config", "derive", "--task", "relax"]) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "no source configuration found" in captured.err


def test_cli_relax_source_can_derive_scf(tmp_path, capsys):
    source = tmp_path / "relax.toml"
    source.write_text(_scf_text(calculation=5), encoding="utf-8")

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "scf",
                "-o",
                str(tmp_path / "scf.toml"),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
    parsed = toml.loads((tmp_path / "scf.toml").read_text(encoding="utf-8"))
    assert parsed["CTRL"]["CALC"] == 0


def test_cli_bands_requires_kpoints_and_warns_about_nbnd(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")
    kpoints = _kpoints(tmp_path)
    output = tmp_path / "bands.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(tmp_path / "scf.toml"),
                "--task",
                "bands",
                "--kpoints",
                str(kpoints),
                "-o",
                str(output),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "empty-band" in captured.err
    assert "[OUT]" not in output.read_text(encoding="utf-8")


def test_cli_bands_without_kpoints_is_input_error(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(tmp_path / "scf.toml"),
                "--task",
                "bands",
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "requires --kpoints" in captured.err


def test_cli_fixed_target_rejects_relax_source(tmp_path, capsys):
    source = tmp_path / "relax.toml"
    source.write_text(_scf_text(calculation=5), encoding="utf-8")
    kpoints = _kpoints(tmp_path)

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "bands",
                "--kpoints",
                str(kpoints),
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "requires an SCF source" in captured.err


def test_cli_output_requires_force(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")
    output = tmp_path / "relax.toml"
    output.write_text("old\n", encoding="utf-8")
    args = [
        "config",
        "derive",
        "--from",
        str(tmp_path / "scf.toml"),
        "--task",
        "relax",
        "-o",
        str(output),
    ]

    assert main(args) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "already exists" in captured.err
    assert output.read_text(encoding="utf-8") == "old\n"

    assert main([*args, "--force"]) == 0
    capsys.readouterr()
    assert output.read_text(encoding="utf-8") != "old\n"


def test_cli_optics_fragment_and_no_saveeig(tmp_path, capsys):
    source = tmp_path / "scf.toml"
    source.write_text(
        _scf_text() + "\n[output]\nsave_eigen = true\n",
        encoding="utf-8",
    )
    optics = tmp_path / "optics.toml"
    optics.write_text("[OPT]\nOMEGAMAX = 10.0\nNEDOS = 100\n", encoding="utf-8")
    output = tmp_path / "optics-result.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "optics",
                "--optics-file",
                str(optics),
                "-o",
                str(output),
                "--force",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    text = output.read_text(encoding="utf-8")

    assert "not inherited" in captured.err
    assert "SAVEEIG" not in text
    assert "[OUT]" not in text
    assert "OMEGAMAX" in text


def test_cli_optics_file_on_non_optics_target_is_input_error(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")
    optics = tmp_path / "optics.toml"
    optics.write_text("[OPT]\nOMEGAMAX = 10.0\n", encoding="utf-8")
    kpoints = _kpoints(tmp_path)

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(tmp_path / "scf.toml"),
                "--task",
                "bands",
                "--kpoints",
                str(kpoints),
                "--optics-file",
                str(optics),
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "only valid with --task optics" in captured.err


def test_cli_md_warning(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(tmp_path / "scf.toml"),
                "--task",
                "md",
                "-o",
                str(tmp_path / "md.toml"),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "warning" in captured.err
    assert "md" in captured.err


def test_cli_default_input_prefers_scf_toml(tmp_path, monkeypatch):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")
    (tmp_path / "ares.toml").write_text(_scf_text(calculation=5), encoding="utf-8")
    kpoints = _kpoints(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "config",
                "derive",
                "--task",
                "bands",
                "--kpoints",
                str(kpoints),
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == 0
    )


def test_cli_dash_output_is_usage_error(tmp_path, capsys):
    (tmp_path / "scf.toml").write_text(_scf_text(), encoding="utf-8")

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(tmp_path / "scf.toml"),
                "--task",
                "relax",
                "-o",
                "-",
            ]
        )
        == EXIT_USAGE
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "configuration output" in captured.err


def test_cli_cell_dofree_for_vc_relax(tmp_path):
    source = tmp_path / "source.toml"
    source.write_text(_scf_text(), encoding="utf-8")
    output = tmp_path / "vc-relax.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "vc-relax",
                "--cell-dofree",
                "2dxy",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    parsed = toml.loads(output.read_text(encoding="utf-8"))
    assert parsed["LATT"]["CELLDOF"] == 10

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "scf",
                "--cell-dofree",
                "2dxy",
                "-o",
                str(tmp_path / "scf.toml"),
            ]
        )
        == EXIT_INPUT
    )


def test_cli_direct_optics_parameters(tmp_path):
    source = tmp_path / "source.toml"
    source.write_text(_scf_text(), encoding="utf-8")
    output = tmp_path / "optics.toml"

    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "optics",
                "--optics-omega-max",
                "1.5",
                "--optics-npoints",
                "800",
                "--optics-broadening",
                "0.01",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    parsed = toml.loads(output.read_text(encoding="utf-8"))
    assert parsed["OPT"] == {"OMEGAMAX": 1.5, "NEDOS": 800, "CSHIFT": 0.01}

    fragment = tmp_path / "optics.toml"
    fragment.write_text("[OPT]\nOMEGAMAX = 3.0\n", encoding="utf-8")
    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(source),
                "--task",
                "optics",
                "--optics-file",
                str(fragment),
                "--optics-omega-max",
                "1.5",
                "-o",
                str(tmp_path / "bad.toml"),
            ]
        )
        == EXIT_INPUT
    )
