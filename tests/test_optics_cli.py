"""CLI tests for native ARES optics extraction and plotting."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_ARTIFACT, EXIT_IO

FIXTURE = Path(__file__).parent / "fixtures" / "optics" / "si2.optics.dat"


def _assert_png(path: Path) -> None:
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_optics_extract_json(capsys):
    assert (
        main(
            [
                "optics",
                "extract",
                "--file",
                str(FIXTURE),
                "--format",
                "json",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.err == ""
    payload = json.loads(captured.out)
    assert payload["kind"] == "optics"
    assert payload["metadata"]["source_schema"] == 1
    assert len(payload["columns"]) == 13
    assert len(payload["rows"]) == 20


def test_optics_extract_default_csv(capsys):
    assert main(["optics", "extract", "--file", str(FIXTURE)]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.startswith("# schema=1\n# kind=optics\n")
    assert "energy_ev,eps1_xx,eps2_xx" in captured.out


def test_optics_extract_dat(capsys):
    assert (
        main(
            [
                "optics",
                "extract",
                "--file",
                str(FIXTURE),
                "--format",
                "dat",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.startswith("# schema=1\n# kind=optics\n")
    assert "energy_ev eps1_xx eps2_xx" in captured.out


def test_optics_extract_uses_config_canonical_file(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    shutil.copy(FIXTURE, run / "si2.optics.dat")
    (run / "ares.toml").write_text(
        '[control]\nprefix = "si2"\noutdir = "."\n',
        encoding="utf-8",
    )

    assert main(["optics", "extract", "--dir", str(run), "--format", "json"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert json.loads(captured.out)["kind"] == "optics"


def test_optics_extract_writes_file_and_refuses_overwrite(tmp_path):
    output = tmp_path / "optics.json"

    assert (
        main(
            [
                "optics",
                "extract",
                "--file",
                str(FIXTURE),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    assert output.is_file()
    assert (
        main(
            [
                "optics",
                "extract",
                "--file",
                str(FIXTURE),
                "--format",
                "json",
                "-o",
                str(output),
            ]
        )
        == EXIT_IO
    )
    assert (
        main(
            [
                "optics",
                "extract",
                "--file",
                str(FIXTURE),
                "--format",
                "json",
                "-o",
                str(output),
                "--force",
            ]
        )
        == 0
    )


def test_optics_extract_missing_artifact_is_artifact_error(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text('[control]\nprefix = "si2"\noutdir = "."\n', encoding="utf-8")

    assert main(["optics", "extract", "--dir", str(run)]) == EXIT_ARTIFACT


def test_optics_plot_default_output(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert main(["optics", "plot", "--file", str(FIXTURE)]) == 0
    captured = capsys.readouterr()

    assert captured.out == ""
    _assert_png(tmp_path / "optics.png")


def test_optics_plot_component_and_part(tmp_path, capsys):
    output = tmp_path / "optics_xx.png"

    assert (
        main(
            [
                "optics",
                "plot",
                "--file",
                str(FIXTURE),
                "--component",
                "xx",
                "--part",
                "real",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    capsys.readouterr()
    _assert_png(output)


def test_optics_plot_refuses_to_overwrite_input(tmp_path):
    source = tmp_path / "si2.png"
    shutil.copy(FIXTURE, source)

    assert main(["optics", "plot", "--file", str(source), "-o", str(source)]) == EXIT_IO


def test_optics_plot_diagonal_only_yscale_and_style_options(tmp_path):
    output = tmp_path / "optics_diag.png"
    assert (
        main(
            [
                "optics",
                "plot",
                "--file",
                str(FIXTURE),
                "--component",
                "all",
                "--diagonal-only",
                "--yscale",
                "symlog",
                "--linthresh",
                "0.05",
                "--figsize",
                "8",
                "4",
                "--dpi",
                "150",
                "--title",
                "Si optics",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    _assert_png(output)
