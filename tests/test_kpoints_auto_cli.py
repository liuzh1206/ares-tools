"""CLI tests for the ASE automatic k-point path."""

from __future__ import annotations

from pathlib import Path

from ares_tools.ares import config
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO


def _structure(tmp_path: Path, name: str = "structure.cell", *, two_d: bool = False) -> Path:
    if two_d:
        lattice = [[3, 0, 0], [0, 3, 0], [0, 0, 10]]
    else:
        lattice = [[3, 0, 0], [0, 3, 0], [0, 0, 3]]
    path = tmp_path / name
    path.write_text(
        "\n".join(
            [
                "auto path structure",
                "1.0",
                *[" ".join(str(component) for component in row) for row in lattice],
                "Si",
                "1",
                "Direct",
                "0 0 0",
            ]
        ),
        encoding="utf-8",
    )
    return path


def _generate(*args: str) -> list[str]:
    return ["kpoints", "generate", "--mode", "line", "--npoints", "8", *args]


def test_cli_auto_path_3d(tmp_path, capsys):
    structure = _structure(tmp_path)
    output = tmp_path / "kpoints.toml"

    assert main(_generate("--auto-path", "--structure", str(structure), "-o", str(output))) == 0
    captured = capsys.readouterr()
    document = config.load(output)["kpoints"]

    assert captured.out == ""
    assert "arestools: note: " in captured.err
    assert "arestools: warning: " not in captured.err
    assert "disconnected segments" in captured.err
    assert document["mode"] == "line"
    assert document["npoints"] == 8
    assert [node[0] for node in document["path"]] == ["G", "X", "M", "G", "R", "X"]


def test_cli_auto_path_2d_reports_pbc(tmp_path, capsys):
    structure = _structure(tmp_path, two_d=True)
    output = tmp_path / "kpoints.toml"

    assert (
        main(
            _generate(
                "--auto-path",
                "--structure",
                str(structure),
                "--pbc",
                "1",
                "1",
                "0",
                "-o",
                str(output),
            )
        )
        == 0
    )
    captured = capsys.readouterr()

    assert "arestools: note: " in captured.err
    assert "arestools: warning: " not in captured.err
    assert "ASE band path uses pbc = [1, 1, 0]" in captured.err
    assert config.load(output)["kpoints"]["path"][0][0] == "M"


def test_cli_auto_path_protects_structure_source(tmp_path, capsys):
    structure = _structure(tmp_path)
    before = structure.read_bytes()

    assert (
        main(
            _generate(
                "--auto-path",
                "--structure",
                str(structure),
                "-o",
                str(structure),
                "--force",
            )
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err
    assert structure.read_bytes() == before


def test_cli_auto_path_missing_structure_is_io_error(tmp_path, capsys):
    assert (
        main(
            _generate(
                "--auto-path",
                "--structure",
                str(tmp_path / "missing.cell"),
            )
        )
        == EXIT_IO
    )
    assert capsys.readouterr().out == ""


def test_cli_auto_path_option_errors(tmp_path, capsys):
    structure = _structure(tmp_path)
    cases = [
        [
            "kpoints",
            "generate",
            "--mode",
            "automatic",
            "--grid",
            "2",
            "2",
            "2",
            "--auto-path",
            "--structure",
            str(structure),
        ],
        _generate("--auto-path"),
        _generate("--auto-path", "--structure", str(structure), "--path", "G:0,0,0;X:0.5,0,0"),
        ["kpoints", "generate", "--mode", "line", "--auto-path", "--structure", str(structure)],
        ["kpoints", "generate", "--mode", "line", "--npoints", "8", "--structure", str(structure)],
        [
            "kpoints",
            "generate",
            "--mode",
            "line",
            "--npoints",
            "8",
            "--pbc",
            "1",
            "1",
            "0",
            "--path",
            "G:0,0,0;X:0.5,0,0",
        ],
        _generate("--auto-path", "--structure", str(structure), "--pbc", "1", "1", "2"),
    ]
    for args in cases:
        assert main(args) == EXIT_INPUT
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err
