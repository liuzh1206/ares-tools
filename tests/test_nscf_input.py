"""Tests for the independent NSCF input-generation command."""

from __future__ import annotations

from pathlib import Path

from ares_tools.ares import config
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO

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


def test_nscf_generates_from_scf(tmp_path):
    output = tmp_path / "nscf.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--kpoints",
                str(_kpoints(tmp_path)),
                "--nbnd",
                "20",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    parsed = config.load(output)
    assert parsed["control"]["calculation"] == "nscf"
    assert parsed["control"]["startingpot"] == "file"
    assert parsed["system"]["nbnd"] == 20
    assert parsed["kpoints"]["mode"] == "line"
    source = config.load(SCF_INPUT)
    assert parsed["system"]["ecutwfc"] == source["system"]["ecutwfc"]
    text = output.read_text(encoding="utf-8")
    assert "[OUT]" in text
    assert "SAVEEIG = true" in text
    assert "SAVEBANDS = false" in text
    assert "FORCES" not in text
    assert "STRESS" not in text
    assert "[CTRL]" in text
    assert "[SYS]" in text
    assert "[KPTS]" in text
    assert 'DFT = "lda"' in text


def test_nscf_default_output_uses_task_name(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--kpoints",
                str(_kpoints(tmp_path)),
            ]
        )
        == 0
    )

    assert (tmp_path / "nscf.toml").is_file()


def test_nscf_direct_line_kpoints(tmp_path):
    output = tmp_path / "nscf.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--kpoints",
                "line",
                "--path",
                "G:0,0,0;X:0.5,0,0",
                "--npoints",
                "20",
                "--nbnd",
                "20",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    parsed = config.load(output)
    assert parsed["kpoints"] == {
        "mode": "line",
        "npoints": 20,
        "path": [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]],
    }
    assert "KWKPATH = [" in output.read_text(encoding="utf-8")


def test_nscf_accepts_gamma_kpoints(tmp_path):
    output = tmp_path / "nscf.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--task",
                "nscf",
                "--kpoints",
                "gamma",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    parsed = config.load(output)
    assert parsed["control"]["calculation"] == "nscf"
    assert parsed["kpoints"] == {"mode": "gamma"}


def test_nscf_optics_output_has_comments(tmp_path):
    output = tmp_path / "optics.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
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

    text = output.read_text(encoding="utf-8")
    lines = {line.split(" = ", 1)[0]: line for line in text.splitlines() if " = " in line}
    assert "# maximum photon energy (Ha)" in lines["OMEGAMAX"]
    assert "# number of frequency grid points" in lines["NEDOS"]
    assert "# interband broadening (Ha)" in lines["CSHIFT"]
    assert "# task code:" in lines["CALC"]
    assert "# save final wavefunction" in lines["SAVEWFC"]
    assert "# write the bands file" in lines["SAVEBANDS"]
    assert "# write the total DOS file" in lines["SAVEDOS"]
    assert "# write the optics file" in lines["SAVEOPTICS"]
    assert "SAVEEIG" not in lines
    assert "# starting potential source" in lines["POTSRC"]
    assert "# number of bands" in lines["NBND"]
    assert "# occupations:" in lines["OCC"]
    assert "# smearing method" in lines["SMEAR"]
    assert "# smearing width (Ha)" in lines["DEGAUSS"]
    assert "# Davidson diagonalization threshold" in lines["DAVTHR"]
    assert "# Davidson subspace dimension" in lines["DAVDIM"]
    assert "# starting wavefunction" in lines["SWFC"]


def test_nscf_auto_path_uses_source_structure(tmp_path):
    structure = (
        Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
    ).resolve()
    source = tmp_path / "scf.toml"
    source.write_text(
        _scf_text().replace('structure = "POSCAR"', f'structure = "{structure}"', 1),
        encoding="utf-8",
    )
    output = tmp_path / "nscf.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(source),
                "--kpoints",
                "line",
                "--auto-path",
                "--npoints",
                "10",
                "--nbnd",
                "20",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    kpoints = config.load(output)["kpoints"]
    assert kpoints["mode"] == "line"
    assert kpoints["npoints"] == 10
    assert len(kpoints["path"]) > 1


def test_nscf_direct_options_require_kpoint_mode(tmp_path, capsys):
    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--path",
                "G:0,0,0;X:0.5,0,0",
                "--npoints",
                "20",
                "-o",
                str(tmp_path / "nscf.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "direct k-point options require --kpoints MODE" in capsys.readouterr().err


def test_nscf_bands_requires_kpoints(tmp_path, capsys):
    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--task",
                "bands",
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "requires --kpoints" in capsys.readouterr().err


def test_nscf_rejects_non_scf_source(tmp_path, capsys):
    source = tmp_path / "relax.toml"
    source.write_text(_scf_text(calculation=5), encoding="utf-8")

    assert (
        main(
            [
                "nscf",
                "--from",
                str(source),
                "--task",
                "bands",
                "--kpoints",
                str(_kpoints(tmp_path)),
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "requires an SCF source" in capsys.readouterr().err


def test_nscf_dos_uses_source_kpoints(tmp_path):
    output = tmp_path / "dos.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--task",
                "dos",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    parsed = config.load(output)
    assert parsed["control"]["calculation"] == "dos"
    assert parsed["control"]["startingpot"] == "file"
    assert parsed["kpoints"] == config.load(SCF_INPUT)["kpoints"]


def test_nscf_optics_direct_parameters(tmp_path):
    output = tmp_path / "optics.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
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

    parsed = config.load(output)
    assert parsed["control"]["calculation"] == "optics"
    assert parsed["optics"] == {"omega_max": 1.5, "npoints": 800, "broadening": 0.01}
    assert "SAVEEIG" not in output.read_text(encoding="utf-8")


def test_nscf_optics_fragment_and_no_saveeig(tmp_path, capsys):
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
                "nscf",
                "--from",
                str(source),
                "--task",
                "optics",
                "--optics-file",
                str(optics),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    text = output.read_text(encoding="utf-8")
    assert "not inherited" in captured.err
    assert "SAVEEIG" not in text
    assert "[OUT]" in text
    assert "SAVEOPTICS = true" in text
    assert "OMEGAMAX" in text


def test_nscf_optics_file_on_non_optics_task(tmp_path, capsys):
    optics = tmp_path / "optics.toml"
    optics.write_text("[OPT]\nOMEGAMAX = 10.0\n", encoding="utf-8")

    assert (
        main(
            [
                "nscf",
                "--from",
                str(SCF_INPUT),
                "--task",
                "bands",
                "--kpoints",
                str(_kpoints(tmp_path)),
                "--optics-file",
                str(optics),
                "-o",
                str(tmp_path / "bands.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "only valid with --task optics" in capsys.readouterr().err


def test_nscf_dry_run_warns_without_writing(tmp_path, capsys):
    source = tmp_path / "scf.toml"
    source.write_text(
        _scf_text() + "\n[output]\nsave_eigen = true\n",
        encoding="utf-8",
    )
    output = tmp_path / "nscf.toml"

    assert (
        main(
            [
                "nscf",
                "--from",
                str(source),
                "--kpoints",
                str(_kpoints(tmp_path)),
                "--dry-run",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    captured = capsys.readouterr()
    assert "not inherited" in captured.err
    assert "no --nbnd specified" in captured.err
    assert not output.exists()


def test_nscf_output_requires_force(tmp_path, capsys):
    output = tmp_path / "nscf.toml"
    output.write_text("old\n", encoding="utf-8")
    arguments = [
        "nscf",
        "--from",
        str(SCF_INPUT),
        "--kpoints",
        str(_kpoints(tmp_path)),
        "-o",
        str(output),
    ]

    assert main(arguments) == EXIT_IO
    assert "already exists" in capsys.readouterr().err
    assert output.read_text(encoding="utf-8") == "old\n"

    assert main([*arguments, "--force"]) == 0
    assert output.read_text(encoding="utf-8") != "old\n"
