"""CLI tests for DOS extract."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_INPUT, EXIT_IO, EXIT_USAGE
from ares_tools.core.units import HARTREE_TO_EV

FIXTURES = Path(__file__).parent / "fixtures" / "ares_runs"
SCF_RUN = FIXTURES / "scf_si_gamma"
SI_RUN = FIXTURES / "pdos_si_gamma"
SPIN_RUN = FIXTURES / "pdos_o2_spin"


def _copy_run(source: Path, tmp_path: Path, name: str = "run") -> Path:
    target = tmp_path / name
    shutil.copytree(source, target)
    return target


def test_default_total_dos(capsys):
    assert main(["dos", "extract", "--dir", str(SI_RUN), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "dos"
    assert payload["metadata"]["source_format"] == "dos"
    assert payload["metadata"]["nspin"] == 1
    assert len(payload["columns"]) == 4
    assert len(payload["rows"]) == 41


def test_kind_pdos(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--kind",
                "pdos",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert captured.err == ""
    assert payload["kind"] == "pdos"
    assert len(payload["columns"]) == 35
    assert len(payload["rows"]) == 41
    assert payload["metadata"]["channels"][0]["label"] == "3s"
    assert len(payload["metadata"]["channels"]) == 32


def test_spin_total_selection(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SPIN_RUN),
                "--spin",
                "down",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert captured.err == ""
    assert payload["kind"] == "dos"
    assert [column["name"] for column in payload["columns"]] == [
        "energy_ha",
        "energy_ev",
        "dos_down_states_per_ev",
    ]
    assert payload["metadata"]["spin_channels"] == [2]
    assert len(payload["rows"]) == 61


def test_spin_pdos_selection(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SPIN_RUN),
                "--kind",
                "pdos",
                "--spin",
                "up",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert captured.err == ""
    assert payload["kind"] == "pdos"
    assert len(payload["columns"]) == 11
    assert payload["columns"][-1]["name"] == "dos_up_states_per_ev"
    assert payload["metadata"]["spin_channels"] == [1]
    assert [channel["channel"] for channel in payload["metadata"]["channels"]] == list(range(1, 9))


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--spin", "up"], "DOS data is not spin-polarized"),
        (["--kind", "pdos", "--spin", "down"], "PDOS data is not spin-polarized"),
    ],
)
def test_scalar_spin_selection_is_an_input_error(args, message, capsys):
    assert main(["dos", "extract", "--dir", str(SI_RUN), *args]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert message in captured.err


def test_explicit_file_and_kind(capsys):
    pdos_path = SI_RUN / "ares.pdos.dat"
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--file",
                str(pdos_path),
                "--kind",
                "pdos",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert json.loads(captured.out)["kind"] == "pdos"

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--file",
                str(pdos_path),
            ]
        )
        == EXIT_ARTIFACT
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "expected an ARES DOS file" in captured.err


def test_explicit_file_is_relative_to_current_directory(tmp_path, monkeypatch, capsys):
    run = _copy_run(SI_RUN, tmp_path)
    monkeypatch.chdir(run)

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(run),
                "--file",
                "ares.pdos.dat",
                "--kind",
                "pdos",
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert json.loads(captured.out)["kind"] == "pdos"


def test_missing_explicit_file_is_an_artifact_error(tmp_path, capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--file",
                str(tmp_path / "missing.dat"),
            ]
        )
        == EXIT_ARTIFACT
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "not found" in captured.err


def test_no_available_artifact_is_an_artifact_error(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control]\n", encoding="utf-8")
    report = {
        "schema": 1,
        "calculation": "pdos",
        "status": "completed",
        "summary": {"converged": None},
        "artifacts": [],
    }
    (run / "ares.json").write_text(json.dumps(report), encoding="utf-8")

    assert main(["dos", "extract", "--dir", str(run)]) == EXIT_ARTIFACT
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "no available dos artifact" in captured.err


def test_default_selection_uses_canonical_pdos_when_report_does_not_list_it(tmp_path, capsys):
    run = _copy_run(SCF_RUN, tmp_path)
    shutil.copyfile(SI_RUN / "ares.pdos.dat", run / "ares.pdos.dat")

    assert main(["dos", "extract", "--dir", str(run), "--kind", "pdos"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.startswith("# schema=1\n# kind=pdos\n")


def test_default_csv_to_stdout(capsys):
    assert main(["dos", "extract", "--dir", str(SI_RUN)]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.startswith("# schema=1\n# kind=dos\n")
    assert "\nenergy_ha,energy_ev,dos_states_per_ev,integrated_states\n" in captured.out


def test_tsv_format(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--kind",
                "pdos",
                "--format",
                "tsv",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    lines = captured.out.splitlines()

    assert captured.err == ""
    assert lines[0] == "# schema=1"
    assert lines[1] == "# kind=pdos"
    assert lines[2].startswith("# columns=")
    assert "\t" in lines[4]
    assert len(lines[4].split("\t")) == 35
    assert len(lines[5].split("\t")) == 35


def test_output_file_and_overwrite_rules(tmp_path, capsys):
    output = tmp_path / "out.json"

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--format",
                "json",
                "--output",
                str(output),
            ]
        )
        == 0
    )
    first = capsys.readouterr()
    assert first.out == ""
    assert first.err == ""
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["kind"] == "dos"
    assert len(payload["rows"]) == 41

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == EXIT_IO
    )
    second = capsys.readouterr()
    assert second.out == ""
    assert "already exists" in second.err
    assert json.loads(output.read_text(encoding="utf-8"))["rows"] == payload["rows"]

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--kind",
                "pdos",
                "--format",
                "json",
                "-o",
                str(output),
                "--force",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert json.loads(output.read_text(encoding="utf-8"))["kind"] == "pdos"


def test_refuses_to_overwrite_the_selected_input_artifact(tmp_path, capsys):
    run = _copy_run(SI_RUN, tmp_path)
    input_path = run / "ares.dos.dat"
    before = input_path.read_bytes()

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(run),
                "--file",
                str(input_path),
                "--format",
                "json",
                "-o",
                str(input_path),
                "--force",
            ]
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "refusing to overwrite" in captured.err
    assert input_path.read_bytes() == before


@pytest.mark.parametrize(
    "args",
    [
        ["--kind", "band"],
        ["--spin", "sideways"],
    ],
)
def test_invalid_choice_is_a_usage_error(args, capsys):
    assert main(["dos", "extract", "--dir", str(SI_RUN), *args]) == EXIT_USAGE
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err


def test_subprocess_non_tty_does_not_wait():
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ares_tools",
            "dos",
            "extract",
            "--dir",
            str(SPIN_RUN),
            "--kind",
            "pdos",
            "--spin",
            "down",
            "--format",
            "json",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["kind"] == "pdos"
    assert payload["metadata"]["spin_channels"] == [2]


def test_dos_wide_csv_is_plain(capsys):
    assert main(["dos", "extract", "--dir", str(SI_RUN), "--wide"]) == 0
    captured = capsys.readouterr()
    lines = captured.out.splitlines()

    assert captured.err == ""
    assert lines[0] == "energy_ev,dos"
    assert not any(line.startswith("#") for line in lines)
    assert len(lines) == 42


def test_dos_wide_spin_columns(capsys):
    assert main(["dos", "extract", "--dir", str(SPIN_RUN), "--wide"]) == 0
    captured = capsys.readouterr()

    assert captured.out.splitlines()[0] == "energy_ev,dos_up,dos_down"


def test_dos_wide_pdos_columns(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--kind",
                "pdos",
                "--wide",
            ]
        )
        == 0
    )
    fields = capsys.readouterr().out.splitlines()[0].split(",")

    assert fields[0] == "energy_ev"
    assert fields[1] == "channel_1"
    assert fields[-1] == "channel_32"
    assert len(fields) == 33


def test_dos_wide_relative_to_fermi(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--wide",
                "--relative-to-fermi",
            ]
        )
        == 0
    )
    rows = capsys.readouterr().out.splitlines()[1:]
    payload = json.loads((SI_RUN / "ares.json").read_text(encoding="utf-8"))
    fermi = payload["summary"]["fermi_energy_ha"] * HARTREE_TO_EV
    first = rows[0].split(",")

    assert float(first[0]) == pytest.approx(-10.0 - fermi)


def test_dos_wide_relative_to_fermi_requires_wide(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--relative-to-fermi",
            ]
        )
        == EXIT_USAGE
    )

    assert capsys.readouterr().out == ""


def test_dos_wide_dat_has_comments(capsys):
    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SI_RUN),
                "--wide",
                "--format",
                "dat",
                "-o",
                "-",
            ]
        )
        == 0
    )
    lines = capsys.readouterr().out.splitlines()

    assert lines[0] == "# schema=1"
    assert lines[1] == "# kind=dos"
    assert lines[2].startswith("# columns=")
    assert lines[3].startswith("# metadata=")
    assert lines[4] == "energy_ev dos"


def test_dat_default_name_and_spin_split(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SPIN_RUN),
                "--kind",
                "total",
                "--wide",
                "--format",
                "dat",
            ]
        )
        == 0
    )
    assert (tmp_path / "ares.arestools.dos.up.dat").is_file()
    assert (tmp_path / "ares.arestools.dos.down.dat").is_file()
    assert not (tmp_path / "ares.arestools.dos.dat").exists()

    assert (
        main(
            [
                "dos",
                "extract",
                "--dir",
                str(SPIN_RUN),
                "--kind",
                "pdos",
                "--wide",
                "--format",
                "dat",
            ]
        )
        == 0
    )
    assert (tmp_path / "ares.arestools.pdos.up.dat").is_file()
    assert (tmp_path / "ares.arestools.pdos.down.dat").is_file()
