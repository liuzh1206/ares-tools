"""CLI tests for kpoints generate."""

from __future__ import annotations

from pathlib import Path

import toml

from ares_tools.ares import config
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, EXIT_USAGE


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _generate(*args: str) -> list[str]:
    return ["kpoints", "generate", *args]


def test_cli_gamma_to_stdout(capsys):
    assert main(_generate("--mode", "gamma")) == 0
    captured = capsys.readouterr()

    assert captured.out == "[KPTS]\nKMODE = 0\n"
    assert captured.err == ""


def test_cli_automatic_and_spacing_to_stdout(capsys):
    assert (
        main(_generate("--mode", "automatic", "--grid", "2", "2", "2", "--shift", "0", "1", "0"))
        == 0
    )
    assert toml.loads(capsys.readouterr().out)["KPTS"] == {
        "KMODE": 1,
        "KGRID": [2, 2, 2],
        "KSHIFT": [0, 1, 0],
    }

    assert main(_generate("--mode", "spacing", "--spacing", "0.2")) == 0
    assert toml.loads(capsys.readouterr().out)["KPTS"] == {
        "KMODE": 2,
        "KSPACING": 0.2,
    }


def test_cli_reduced_to_stdout(capsys):
    matrix = "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0"

    assert main(_generate("--mode", "reduced", "--generators", matrix)) == 0
    captured = capsys.readouterr()
    assert "KGEN = [\n" in captured.out
    assert "  [0.0, 0.125, 0.125],\n" in captured.out
    assert toml.loads(captured.out)["KPTS"] == {
        "KMODE": 5,
        "KGEN": [[0.0, 0.125, 0.125], [0.125, 0.0, 0.125], [0.125, 0.125, 0.0]],
    }


def test_cli_explicit_from_file(tmp_path, capsys):
    points = _write(tmp_path, "points.txt", "0 0 0 0.25\n0.5 0 0 0.75\n")

    assert main(_generate("--mode", "explicit", "--points", str(points))) == 0
    captured = capsys.readouterr()

    assert "KPOINTS = [\n" in captured.out
    assert "  [0.0, 0.0, 0.0, 0.25],\n" in captured.out
    assert toml.loads(captured.out)["KPTS"] == {
        "KMODE": 3,
        "KPOINTS": [[0.0, 0.0, 0.0, 0.25], [0.5, 0.0, 0.0, 0.75]],
    }
    assert captured.err == ""


def test_cli_line_from_text_and_file(tmp_path, capsys):
    assert main(_generate("--mode", "line", "--npoints", "4", "--path", "0,0,0;0.5,0,0")) == 0
    assert toml.loads(capsys.readouterr().out)["KPTS"] == {
        "KMODE": 4,
        "NKPTS": 4,
        "KWKPATH": [[0.0, 0.0, 0.0], [0.5, 0.0, 0.0]],
    }

    path_file = _write(tmp_path, "path.txt", "# path\n0,0,0\n0.5,0,0\n")
    assert main(_generate("--mode", "line", "--npoints", "4", "--path-file", str(path_file))) == 0
    assert toml.loads(capsys.readouterr().out)["KPTS"]["KWKPATH"] == [
        [0.0, 0.0, 0.0],
        [0.5, 0.0, 0.0],
    ]


def test_cli_line_path_renders_multiline(tmp_path, capsys):
    assert main(_generate("--mode", "line", "--npoints", "4", "--path", "G:0,0,0;X:0.5,0,0")) == 0
    captured = capsys.readouterr()

    assert "KWKPATH = [" in captured.out
    assert '  ["G", 0.0, 0.0, 0.0],\n' in captured.out
    assert '  ["X", 0.5, 0.0, 0.0],\n' in captured.out
    assert "]" in captured.out
    output = tmp_path / "kpoints.toml"
    output.write_text(captured.out, encoding="utf-8")
    assert config.load(output)["kpoints"]["path"] == [
        ["G", 0.0, 0.0, 0.0],
        ["X", 0.5, 0.0, 0.0],
    ]


def test_cli_output_file_and_force(tmp_path, capsys):
    output = tmp_path / "kpoints.toml"

    assert main(_generate("--mode", "gamma", "-o", str(output))) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert output.read_text(encoding="utf-8") == "[KPTS]\nKMODE = 0\n"

    assert main(_generate("--mode", "gamma", "-o", str(output))) == EXIT_IO
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err

    assert main(_generate("--mode", "gamma", "-o", str(output), "--force")) == 0
    assert output.read_text(encoding="utf-8") == "[KPTS]\nKMODE = 0\n"


def test_cli_does_not_overwrite_points_source(tmp_path, capsys):
    points = _write(tmp_path, "points.txt", "0 0 0 1.0\n")
    before = points.read_bytes()

    assert (
        main(
            _generate(
                "--mode",
                "explicit",
                "--points",
                str(points),
                "-o",
                str(points),
                "--force",
            )
        )
        == EXIT_IO
    )
    captured = capsys.readouterr()

    assert captured.out == ""
    assert captured.err
    assert points.read_bytes() == before


def test_cli_rejects_mode_specific_mixtures(tmp_path, capsys):
    path_file = _write(tmp_path, "path.txt", "G:0,0,0\nX:0.5,0,0\n")
    cases = [
        _generate("--mode", "gamma", "--grid", "2", "2", "2"),
        _generate("--mode", "automatic", "--grid", "2", "2", "2", "--spacing", "0.2"),
        _generate(
            "--mode",
            "line",
            "--npoints",
            "4",
            "--path",
            "G:0,0,0;X:0.5,0,0",
            "--path-file",
            str(path_file),
        ),
        _generate("--mode", "automatic", "--grid", "2", "2", "2", "--path-file", str(path_file)),
        _generate("--mode", "line", "--npoints", "4"),
        _generate("--mode", "line", "--path", "G:0,0,0;X:0.5,0,0"),
        _generate("--mode", "explicit"),
        _generate("--mode", "reduced"),
        _generate("--mode", "reduced", "--generators", "1,0,0;0,1,0;1,1,0"),
    ]
    for args in cases:
        assert main(args) == EXIT_INPUT
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err


def test_cli_missing_input_files_are_io_errors(tmp_path, capsys):
    assert (
        main(_generate("--mode", "explicit", "--points", str(tmp_path / "missing.txt"))) == EXIT_IO
    )
    assert capsys.readouterr().out == ""

    assert (
        main(
            _generate(
                "--mode", "line", "--npoints", "4", "--path-file", str(tmp_path / "missing.txt")
            )
        )
        == EXIT_IO
    )
    assert capsys.readouterr().out == ""


def test_cli_usage_errors(capsys):
    assert main(["kpoints", "generate"]) == EXIT_USAGE
    assert capsys.readouterr().out == ""

    assert main(_generate("--mode", "bogus")) == EXIT_USAGE
    assert capsys.readouterr().out == ""
