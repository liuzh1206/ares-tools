"""CLI 入口、参数框架、菜单和错误映射测试。"""

from __future__ import annotations

import argparse
import importlib
import io
import os
import sys
from pathlib import Path

import pytest

from ares_tools import __version__
from ares_tools.ares.structures import read_structure
from ares_tools.cli import main, menu
from ares_tools.core.errors import (
    EXIT_ARTIFACT,
    EXIT_INPUT,
    EXIT_INTERNAL,
    EXIT_IO,
    EXIT_OPTIONAL_DEPENDENCY,
    EXIT_USAGE,
    AresToolsError,
    ArtifactError,
    FileIOError,
    InputError,
    OptionalDependencyError,
    UsageError,
)
from ares_tools.core.schemas import ARES_REPORT_SCHEMA

cli_main = importlib.import_module("ares_tools.cli.main")

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


class _GuardStdin:
    def __init__(self, is_tty: bool = False) -> None:
        self._is_tty = is_tty

    def isatty(self) -> bool:
        return self._is_tty

    def read(self, *args, **kwargs):
        raise AssertionError("stdin must not be read")

    def readline(self, *args, **kwargs):
        raise AssertionError("stdin must not be read")


def _set_non_tty(monkeypatch) -> None:
    monkeypatch.setattr(cli_main, "_is_interactive", lambda: False)
    monkeypatch.setattr(sys, "stdin", _GuardStdin(is_tty=False))


def test_version(capsys):
    assert main(["--version"]) == 0
    captured = capsys.readouterr()
    assert captured.out == (f"arestools {__version__} (ARES report schema {ARES_REPORT_SCHEMA})\n")
    assert captured.err == ""


def test_help(capsys):
    assert main(["--help"]) == 0
    captured = capsys.readouterr()
    assert "usage: arestools" in captured.out
    assert "--version" in captured.out
    assert "--menu" not in captured.out
    assert captured.err == ""


def test_no_args_non_tty(monkeypatch, capsys):
    _set_non_tty(monkeypatch)
    assert main([]) == EXIT_USAGE
    captured = capsys.readouterr()
    assert "usage: arestools" in captured.out
    assert "non-interactive" in captured.err


def test_removed_menu_flag_is_usage_error(monkeypatch, capsys):
    _set_non_tty(monkeypatch)
    assert main(["--menu"]) == EXIT_USAGE
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "unrecognized arguments: --menu" in captured.err


def test_removed_pao_output_flag_is_usage_error(monkeypatch, capsys):
    _set_non_tty(monkeypatch)
    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "--pao-output",
                "pao-out",
                "-o",
                "projection.toml",
            ]
        )
        == EXIT_USAGE
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "unrecognized arguments: --pao-output" in captured.err


def test_tty_menu_runs_equivalent_cli(monkeypatch, capsys):
    monkeypatch.setattr(cli_main, "_is_interactive", lambda: True)
    responses = iter(["12", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert main([]) == 0

    captured = capsys.readouterr()
    assert "arestools menu" in captured.out
    assert "arestools --help" in captured.out
    assert "usage: arestools" in captured.out
    assert captured.err == ""


def test_menu_version_entry(monkeypatch, capsys):
    responses = iter(["13", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert calls == [("--version",)]
    assert "arestools --version" in captured.out
    assert "NSCF / PAO input generation" in captured.out
    assert "Configuration check / apply" in captured.out
    assert "Derive" not in captured.out
    assert captured.err == ""


def test_menu_config_init_remembers_settings(monkeypatch, capsys):
    responses = iter(
        [
            "1",
            "3",
            "2",
            "2 2 2",
            "",
            "1",
            "r",
            "7",
            "y",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "SCF/relax input generation" in captured.out
    assert "Structure = ares.cell (default)" in captured.out
    assert "Outdir    = out (default)" in captured.out
    assert "K-points  = automatic grid=2 2 2" in captured.out
    assert "(required)" in captured.out
    assert "K-point mode" in captured.out
    assert "gamma: Gamma only" in captured.out
    assert "1=gamma 2=automatic" in captured.out
    assert "Grid (NX NY NZ; k-point mesh, e.g. 4 4 4) [4 4 4]:" in captured.out
    assert "Overwrite = no" in captured.out
    lines = [line.strip() for line in captured.out.splitlines()]
    assert "5. Output path" in lines
    assert "6. Overwrite output (no)" in lines
    assert "3. K-points (required)" in lines
    assert "3. K-points (automatic)" in lines
    assert calls == [
        (
            "config",
            "init",
            "--task",
            "relax",
            "--kpoints",
            "automatic",
            "--grid",
            "2",
            "2",
            "2",
            "-o",
            "relax.toml",
        )
    ]


def test_menu_overwrite_is_a_separate_option(monkeypatch, capsys):
    responses = iter(["1", "3", "2", "2 2 2", "", "6", "y", "7", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Overwrite = yes" in captured.out
    assert calls[0][-1] == "--force"


def test_menu_inspect_builds_cli_argv(monkeypatch, capsys):
    responses = iter(["5", "1", "run", "5", "y", "6"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Current settings:" in captured.out
    assert calls == [("inspect", "--dir", "run", "--json")]
    assert ">>> arestools inspect \\\n    --dir run \\\n    --json" in captured.out


@pytest.mark.parametrize(
    ("intent", "choice", "default_output", "extra"),
    [
        (
            "projection",
            "2",
            "pao_projection.toml",
            [],
        ),
        (
            "uv",
            "3",
            "pao_uv.toml",
            ["--pao-acbn0", "--pao-acbn0-max-iter", "1"],
        ),
    ],
)
def test_menu_pao_model_forms(intent, choice, default_output, extra, monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", choice, "1", str(source), "6", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Current settings" in captured.out
    assert calls == [
        (
            "pao",
            intent,
            "--from",
            str(source),
            "-o",
            default_output,
            "--nbnd",
            "8",
            "--pao-basis",
            "auto",
            "--pao-threshold",
            "0.95",
            "--pao-shift",
            "overlap",
            "--pao-nspinor",
            "1",
            "--pao-interp",
            *extra,
        )
    ]


def test_menu_pao_properties_form(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(
        [
            "2",
            "4",
            "1",
            str(source),
            "2",
            "1 2 3 5-6",
            "3",
            "line",
            "text",
            "G:0,0,0;X:0.5,0,0",
            "20",
            "7",
            "y",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Current settings" in captured.out
    assert "  1. hk" in captured.out
    assert "  16. conductivity" in captured.out
    assert "Enter numbers or ranges (e.g. 1 2 3 or 2 4-6)" in captured.out
    assert "Band k-points (pao_bands line path)" in captured.out
    assert calls == [
        (
            "pao",
            "properties",
            "--from",
            str(source),
            "-o",
            "pao_properties.toml",
            "--pao-hk",
            "--pao-z2pack",
            "--pao-bands",
            "--pao-optics",
            "--pao-transport",
            "--kpoints",
            "line",
            "--path",
            "G:0,0,0;X:0.5,0,0",
            "--npoints",
            "20",
        )
    ]


def test_menu_pao_property_parameters_cover_cli_options():
    from ares_tools.ares.pao import PAO_PROPERTY_DEFAULTS
    from ares_tools.cli import options as cli_options

    expected = set(cli_options._PAO_PROPERTY_VALUE_KEYS) | {"pao_adaptive"}
    actual = {spec.key for spec in menu._PAO_PROPERTY_PARAMETERS}
    defaults = {key for task_defaults in PAO_PROPERTY_DEFAULTS.values() for key in task_defaults}

    assert actual == expected
    assert defaults <= actual


def test_menu_pao_properties_requires_band_kpoints(monkeypatch, capsys):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "4", "1", str(source), "2", "1 2 3 5-6", "7", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Band k-points are not set." in output
    assert "choose option 3 (Band k-points)" in output
    assert calls == []


def test_menu_pao_properties_uses_source_line_kpoints(monkeypatch, capsys, tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "."\n'
        '[pao]\npao_basis = "upf"\n'
        '[kpoints]\nmode = "line"\nnpoints = 4\n'
        'path = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n',
        encoding="utf-8",
    )
    responses = iter(["2", "4", "1", str(source), "2", "3", "7", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "K-points  = source/snapshot line path" in output
    assert calls == [
        (
            "pao",
            "properties",
            "--from",
            str(source),
            "-o",
            "pao_properties.toml",
            "--pao-bands",
        )
    ]


def test_menu_pao_property_function_parameters(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(
        [
            "2",
            "4",
            "1",
            str(source),
            "2",
            "4 5 6",
            "3",
            "3",
            "",
            "0 10 501",
            "",
            "",
            "",
            "",
            "4",
            "",
            "",
            "0 2 101",
            "0",
            "6",
            "y",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Function parameters" in captured.out
    assert "Optics parameters" in captured.out
    assert "Transport parameters" in captured.out
    assert "ARES default: 0.0 10.0 501.0" in captured.out
    assert "ARES default: -2.0 2.0 500.0" in captured.out
    assert calls == [
        (
            "pao",
            "properties",
            "--from",
            str(source),
            "-o",
            "pao_properties.toml",
            "--pao-dos",
            "--pao-optics",
            "--pao-transport",
            "--pao-optics-energy",
            "0.0",
            "10.0",
            "501",
            "--pao-transport-energy",
            "0.0",
            "2.0",
            "101",
        )
    ]


def test_menu_pao_property_failure_keeps_form_settings(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "4", "1", str(source), "2", "1", "6", "y", "0", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 5) == 0

    captured = capsys.readouterr()
    assert len(calls) == 1
    assert "PAO properties input (ares-pao)" in captured.out
    assert f"Source    = {source}" in captured.out


def _nscf_line_kpoints() -> list[str]:
    return ["3", "6", "2", "G:0,0,0;X:0.5,0,0", "20"]


def test_menu_nscf_default(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "1", "2", str(source), *_nscf_line_kpoints(), "8", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Fixed-potential input (NSCF/bands/DOS/PDOS/optics)" in captured.out
    assert "Calculation" in captured.out
    assert calls == [
        (
            "nscf",
            "--task",
            "nscf",
            "--from",
            str(source),
            "--kpoints",
            "line",
            "--path",
            "G:0,0,0;X:0.5,0,0",
            "--npoints",
            "20",
            "--nbnd",
            "8",
        )
    ]


def test_menu_nscf_accepts_gamma_kpoints(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "1", "2", str(source), "3", "1", "8", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "nscf",
            "--task",
            "nscf",
            "--from",
            str(source),
            "--kpoints",
            "gamma",
            "--nbnd",
            "8",
        )
    ]


def test_menu_nscf_autofills_source_kpoints_and_nbnd(monkeypatch, capsys):
    responses = iter(["2", "1", "2", str(SCF_INPUT), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "K-points    = gamma" in output
    assert "NBND        = 8" in output


def test_menu_nscf_attach_pao(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "1", "2", str(source), *_nscf_line_kpoints(), "7", "y", "9", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Attach PAO" in captured.out
    assert "PAO" in captured.out
    assert calls == [
        (
            "nscf",
            "--task",
            "nscf",
            "--from",
            str(source),
            "--kpoints",
            "line",
            "--path",
            "G:0,0,0;X:0.5,0,0",
            "--npoints",
            "20",
            "--nbnd",
            "8",
            "--attach-pao",
            "--pao-basis",
            "auto",
            "--pao-threshold",
            "0.95",
            "--pao-shift",
            "overlap",
            "--pao-nspinor",
            "1",
            "--pao-interp",
        )
    ]


def test_menu_nscf_failure_keeps_form_settings(monkeypatch, capsys, tmp_path):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(["2", "1", "2", str(source), *_nscf_line_kpoints(), "8", "y", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 5) == 0

    captured = capsys.readouterr()
    assert len(calls) == 1
    assert "Fixed-potential input (NSCF/bands/DOS/PDOS/optics)" in captured.out
    assert f"Source SCF  = {source}" in captured.out


def test_menu_nscf_optics_direct(monkeypatch, capsys):
    source = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    responses = iter(
        ["2", "1", "1", "optics", "2", str(source), "7", "direct", "1.5", "800", "0.01", "8", "y"]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "nscf",
            "--task",
            "optics",
            "--from",
            str(source),
            "--kpoints",
            "gamma",
            "--nbnd",
            "8",
            "--optics-omega-max",
            "1.5",
            "--optics-npoints",
            "800",
            "--optics-broadening",
            "0.01",
        )
    ]


def _warn_source(tmp_path: Path, *, with_nbnd: bool = True) -> Path:
    source = tmp_path / "scf-with-out.toml"
    text = (
        Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
    ).read_text(encoding="utf-8")
    if not with_nbnd:
        text = "\n".join(line for line in text.splitlines() if not line.strip().startswith("nbnd"))
    source.write_text(
        text + "\n[output]\nsave_eigen = true\n",
        encoding="utf-8",
    )
    return source


def test_menu_nscf_preflight_warnings_force_continue(monkeypatch, capsys, tmp_path):
    source = _warn_source(tmp_path)
    responses = iter(["2", "1", "2", str(source), *_nscf_line_kpoints(), "8", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0, preflight=main) == 0

    captured = capsys.readouterr()
    assert "the source [OUT] section is not inherited" in captured.err
    assert "edit option 2 (Source SCF input)" in captured.err
    assert "Run this command? [y/N]" in captured.out
    output = captured.out
    preview_at = output.index(">>> arestools nscf")
    confirm_at = output.index("Run this command?", preview_at)
    assert "Current settings:" in output[preview_at:confirm_at]
    assert calls == [
        (
            "nscf",
            "--task",
            "nscf",
            "--from",
            str(source),
            "--kpoints",
            "line",
            "--path",
            "G:0,0,0;X:0.5,0,0",
            "--npoints",
            "20",
            "--nbnd",
            "8",
        )
    ]


def test_menu_nscf_preflight_warning_defaults_to_no(monkeypatch, capsys, tmp_path):
    source = _warn_source(tmp_path)
    responses = iter(["2", "1", "2", str(source), *_nscf_line_kpoints(), "8", "", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0, preflight=main) == 0

    captured = capsys.readouterr()
    assert "Run this command? [y/N]" in captured.out
    assert "the source [OUT] section is not inherited" in captured.err
    assert calls == []


def test_menu_no_warnings_defaults_to_yes(monkeypatch, capsys):
    responses = iter(["2", "1", "2", str(SCF_INPUT), *_nscf_line_kpoints(), "5", "20", "8", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0, preflight=main) == 0

    captured = capsys.readouterr()
    assert "Run this command? [Y/n]" in captured.out
    assert calls == [
        (
            "nscf",
            "--task",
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
        )
    ]


def test_menu_note_does_not_flip_confirmation(monkeypatch, capsys):
    calls = []

    def execute(argv):
        calls.append(tuple(argv))
        return 0

    def preflight(argv):
        print(
            "arestools: note: ASE default path has 2 disconnected segments",
            file=sys.stderr,
        )
        return 0

    def reply(prompt=""):
        print(prompt, end="")
        return "y"

    monkeypatch.setattr("builtins.input", reply)
    ctx = menu.MenuContext(execute=execute, preflight=preflight)

    assert menu._execute(ctx, ["nscf"], confirm=True, preflight=True) == 0

    captured = capsys.readouterr()
    assert "Run this command? [Y/n]" in captured.out
    assert "*** NOTE ASE default path has 2 disconnected segments" in captured.err
    assert "*** WARNING" not in captured.err
    assert "HINT" not in captured.err
    assert calls == [("nscf",)]


def test_menu_pao_model_preflight_warnings(monkeypatch, capsys, tmp_path):
    source = _warn_source(tmp_path, with_nbnd=False)
    responses = iter(["2", "2", "1", str(source), "6", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0, preflight=main) == 0

    captured = capsys.readouterr()
    assert "the source [OUT] section is not inherited" in captured.err
    assert "no --nbnd specified" in captured.err
    assert "edit option 1 (Source SCF input)" in captured.err
    assert "choose option 4 (NBND)" in captured.err
    assert "Run this command? [y/N]" in captured.out
    assert calls == [
        (
            "pao",
            "projection",
            "--from",
            str(source),
            "-o",
            "pao_projection.toml",
            "--pao-basis",
            "auto",
            "--pao-threshold",
            "0.95",
            "--pao-shift",
            "overlap",
            "--pao-nspinor",
            "1",
            "--pao-interp",
        )
    ]


def test_menu_structure_supercell(monkeypatch, capsys, tmp_path):
    source = tmp_path / "ares.cell"
    source.write_bytes(
        (
            Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
        ).read_bytes()
    )
    output = tmp_path / "super.cell"
    responses = iter(["4", "1", str(source), "2", "1", "2 2 1", "2", str(output), "3", "n", "4"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "1. Structure file" in captured.out
    assert f"Structure = {source}" in captured.out
    assert calls == [
        (
            "structure",
            "supercell",
            str(source),
            "-o",
            str(output),
            "--repeat",
            "2",
            "2",
            "1",
        )
    ]


def test_menu_structure_file_persists(monkeypatch, capsys, tmp_path):
    source = tmp_path / "ares.cell"
    source.write_bytes(
        (
            Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
        ).read_bytes()
    )
    responses = iter(["4", "1", str(source), "0", "4", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert captured.out.count(f"Structure = {source}") >= 2
    assert calls == []


def test_menu_structure_vacuum_axis(monkeypatch, capsys, tmp_path):
    source = tmp_path / "ares.cell"
    source.write_bytes(
        (
            Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
        ).read_bytes()
    )
    output = tmp_path / "slab.cell"
    responses = iter(
        ["4", "1", str(source), "4", "1", "5", "2", "a", "3", str(output), "4", "n", "5"]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "structure",
            "vacuum",
            str(source),
            "-o",
            str(output),
            "--thickness",
            "5.0",
            "--axis",
            "a",
        )
    ]


def test_menu_retries_invalid_three_number_input(monkeypatch, capsys):
    responses = iter(["1", "3", "2", "2", "2 2 2", "", "7", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Grid must contain exactly 3 integers" in captured.out
    assert captured.out.count("Grid must contain exactly 3 integers") == 1
    assert calls[0][calls[0].index("--grid") : calls[0].index("--grid") + 4] == (
        "--grid",
        "2",
        "2",
        "2",
    )


def test_menu_retries_invalid_generators(monkeypatch, capsys):
    responses = iter(
        [
            "1",
            "3",
            "4",
            "q",
            "0,0.125,0.125;0.125,0,0.125;0.125,0.125,0",
            "",
            "7",
            "y",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "reduced k-point generators must contain three rows" in captured.out
    assert calls
    assert "q" not in calls[0]


def test_menu_config_check_form(monkeypatch, capsys):
    responses = iter(["11", "1", "1", "custom.toml", "2", "y", "3"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Check configuration" in captured.out
    assert calls == [("config", "check", "custom.toml", "--json")]


def test_menu_config_apply_form(monkeypatch, capsys):
    responses = iter(["11", "2", "1", "target.toml", "2", "fragment.toml", "3", "y", "4", "y", "5"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Apply section fragment" in captured.out
    assert calls == [
        (
            "config",
            "apply",
            "--target",
            "target.toml",
            "--fragment",
            "fragment.toml",
            "--replace",
            "--dry-run",
        )
    ]


def test_menu_bands_extract_form(monkeypatch, capsys):
    responses = iter(
        [
            "6",
            "1",
            "1",
            "run",
            "2",
            "bands.toml",
            "3",
            "si2",
            "4",
            "out",
            "5",
            "",
            "7",
            "up",
            "8",
            "dat",
            "9",
            "y",
            "10",
            "y",
            "11",
            "",
            "12",
            "n",
            "13",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Bands extraction" in captured.out
    assert calls == [
        (
            "bands",
            "extract",
            "--dir",
            "run",
            "--config",
            "bands.toml",
            "--prefix",
            "si2",
            "--outdir",
            "out",
            "--spin",
            "up",
            "--format",
            "dat",
            "--wide",
            "--relative-to-fermi",
        )
    ]


def test_menu_bands_plot_locator_form(monkeypatch, capsys):
    responses = iter(
        [
            "6",
            "2",
            "1",
            "run",
            "2",
            "bands.toml",
            "3",
            "si2",
            "4",
            "out",
            "5",
            "data.dat",
            "7",
            "b.png",
            "8",
            "n",
            "9",
            "n",
            "10",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "Bands plot" in captured.out
    assert calls == [
        (
            "bands",
            "plot",
            "--dir",
            "run",
            "--config",
            "bands.toml",
            "--prefix",
            "si2",
            "--outdir",
            "out",
            "--file",
            "data.dat",
            "-o",
            "b.png",
        )
    ]


def test_menu_dos_plot_locator_form(monkeypatch, capsys):
    responses = iter(
        [
            "7",
            "2",
            "1",
            "run",
            "2",
            "dos.toml",
            "3",
            "si2",
            "4",
            "out",
            "5",
            "dos.dat",
            "7",
            "d.png",
            "8",
            "n",
            "9",
            "n",
            "10",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    captured = capsys.readouterr()
    assert "DOS plot" in captured.out
    assert calls == [
        (
            "dos",
            "plot",
            "--dir",
            "run",
            "--kind",
            "total",
            "--config",
            "dos.toml",
            "--prefix",
            "si2",
            "--outdir",
            "out",
            "--file",
            "dos.dat",
            "-o",
            "d.png",
        )
    ]


def test_menu_bands_plot_autofills_prefix_from_config(monkeypatch, capsys, tmp_path):
    (tmp_path / "scf.toml").write_text('[control]\nPREFIX = "si2"\n', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    responses = iter(["6", "2", "2", "scf.toml", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix override = si2" in capsys.readouterr().out


def test_menu_bands_plot_autofills_prefix_from_directory(monkeypatch, capsys, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "si2.bands.dat").write_text("data", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    responses = iter(["6", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix override = si2" in capsys.readouterr().out


def test_menu_structure_failure_keeps_form_settings(monkeypatch, capsys, tmp_path):
    source = tmp_path / "ares.cell"
    source.write_bytes(
        (
            Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
        ).read_bytes()
    )
    output = tmp_path / "super.cell"
    output.write_text("old\n", encoding="utf-8")
    responses = iter(
        [
            "4",
            "1",
            str(source),
            "2",
            "1",
            "2 2 1",
            "2",
            str(output),
            "3",
            "n",
            "4",
            "3",
            "y",
            "4",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(main) == 0

    captured = capsys.readouterr()
    assert "Command exited with code" not in captured.err
    assert ">>> arestools structure supercell" in captured.out
    assert "!!! ERROR arestools: output file already exists" in captured.err
    assert (
        "    HINT choose option 2 (Output structure) or option 3 (Overwrite output), "
        "or pass --force to replace it" in captured.err
    )
    assert read_structure(output).natoms == 8


def test_menu_inspect_missing_file_keeps_form_settings(monkeypatch, capsys, tmp_path):
    run_dir = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma"
    missing = tmp_path / "missing.toml"
    responses = iter(["5", "1", str(run_dir), "2", str(missing), "6", "2", "-", "6"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(main) == 0

    captured = capsys.readouterr()
    assert "Command exited with code" not in captured.err
    assert "!!! ERROR arestools:" in captured.err
    assert (
        "    HINT check that the path exists and is readable; edit option 2 (Config file)."
        in captured.err
    )
    assert f"Run dir   = {run_dir}" in captured.out


class _TtyBuffer(io.StringIO):
    def isatty(self) -> bool:
        return True


class _TtyInput:
    def isatty(self) -> bool:
        return True


def test_menu_nscf_auto_values_stay_neutral_until_manual(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    responses = iter(["2", "1", "2", str(SCF_INPUT), "5", "20", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[32m  Source SCF" in output
    assert "\033[32m  K-points" not in output
    assert "\033[32m  NBND        = 8" not in output
    assert "\033[32m  NBND        = 20" in output


def test_menu_bands_kpoints_warns_after_scf_source(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    responses = iter(["2", "1", "1", "bands", "2", str(SCF_INPUT), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[33m3. K-points" in output
    assert "\033[33m  K-points" in output


def test_menu_bands_warns_for_auto_source_line_kpoints(monkeypatch, tmp_path):
    source = tmp_path / "scf.toml"
    source.write_text(
        SCF_INPUT.read_text(encoding="utf-8").split("[kpoints]")[0]
        + (
            "[kpoints]\nmode = 4\nnpoints = 20\n"
            'path = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n'
        ),
        encoding="utf-8",
    )
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    responses = iter(["2", "1", "1", "bands", "2", str(source), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "K-points    = line path=text npoints=20" in output
    assert "\033[33m3. K-points" in output
    assert "\033[33m  K-points" in output


def test_menu_prefix_error_color_for_ambiguous_directory(monkeypatch, tmp_path):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    monkeypatch.chdir(tmp_path)
    data_dir = tmp_path / "out"
    data_dir.mkdir()
    (data_dir / "alpha.bands.dat").write_text("data", encoding="utf-8")
    (data_dir / "beta.bands.dat").write_text("data", encoding="utf-8")
    responses = iter(["6", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[31m3. Prefix override (optional)" in output
    assert "\033[31m  Prefix override = -" in output


def test_menu_field_colors_show_required_and_user_set_states(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    responses = iter(["2", "1", "2", str(SCF_INPUT), "5", "20", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[31m2. Source SCF input" in output
    assert "\033[31m3. K-points" in output
    assert "\033[32m2. Source SCF input" in output
    assert "\033[32m5. NBND (optional)" in output
    assert "\033[31m4. Output config" not in output
    assert "\033[32m4. Output config" not in output
    assert "\033[31m  Source SCF  = not set (required)" in output
    assert f"\033[32m  Source SCF  = {SCF_INPUT}" in output
    assert "\033[31m  K-points    = not set (required)" in output
    assert "\033[32m  NBND        = 20" in output
    assert "\033[32m  Output      = nscf.toml (default)" not in output


def test_menu_config_init_field_colors(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    responses = iter(["1", "3", "gamma", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[31m3. K-points (required)" in output
    assert "\033[32m3. K-points (gamma)" in output
    assert "\033[31m  K-points  = not set (required)" in output
    assert "\033[32m  K-points  = gamma" in output
    assert "\033[32m  Task      = scf" not in output
    assert "\033[32m  Structure = ares.cell (default)" not in output


def test_menu_structure_summary_colors(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    structure = (
        Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
    )
    responses = iter(["4", "1", str(structure), "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = out.getvalue()
    assert "\033[32m  Structure = " + str(structure) in output
    assert "\033[32m1. Structure file (ares.cell)" in output
    assert "\033[32m  Structure = ares.cell (default)" not in output


def test_menu_numbered_functional_and_xc_choices(monkeypatch, capsys):
    responses = iter(["1", "4", "2", "3", "1", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    captured = capsys.readouterr()
    assert "1=default 2=pbe 3=pbe0 4=hse06 5=b3lyp 6=lda 7=scan 8=r2scan" in captured.out
    assert "1=builtin 2=libxc" in captured.out
    assert "Advanced  = dft=pbe0, xc=builtin" in captured.out


def test_menu_terminal_columns_prefers_actual_tty_over_columns(monkeypatch):
    from ares_tools.cli.menu import engine as menu_engine

    class _Stdout:
        def fileno(self):
            return 1

    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setattr(sys, "stdout", _Stdout())
    monkeypatch.setattr(
        menu_engine.os,
        "get_terminal_size",
        lambda fd: os.terminal_size((40, 24)),
    )

    assert menu._line_rows("x" * 41) == 2


def test_menu_clears_wrapped_command_diagnostic(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(
        menu.shutil,
        "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((40, 24)),
    )
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    message = "x" * 130

    def execute(argv):
        print(f"arestools: {message}", file=sys.stderr)
        return 5

    screen = menu._Screen()
    ctx = menu.MenuContext(execute=execute, screen=screen)

    menu._execute(ctx, ["config", "init"])
    expected = sum(menu._line_rows(line) for line in menu._command_preview(["config", "init"]))
    expected += sum(
        menu._line_rows(part)
        for part in menu._wrapped_prefixed("!!! ERROR ", f"arestools: {message}", enabled=True)
    )
    assert screen._command_lines == expected

    menu._execute(ctx, ["config", "init"])

    assert f"\033[{expected}A" in out.getvalue()


def test_menu_clears_previous_command_and_error_block(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())

    def execute(argv):
        print("arestools: boom", file=sys.stderr)
        return 5

    screen = menu._Screen()
    ctx = menu.MenuContext(execute=execute, screen=screen)

    menu._execute(ctx, ["config", "init"])
    menu._execute(ctx, ["config", "init"])

    output = out.getvalue()
    assert output.count("arestools config init") == 2
    assert "\033[36m>>> arestools config init" in output
    assert "\033[2A" in output
    assert "\033[31m!!! ERROR arestools: boom" in err.getvalue()
    assert "arestools: boom" in err.getvalue()


def test_menu_wraps_long_error_and_hint_with_aligned_continuations(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(
        menu.shutil,
        "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((40, 24)),
    )
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())

    screen = menu._Screen()
    screen.error(
        "PAO properties require an existing PAO model input with a long explanation",
        hint=(
            "use pao projection or pass an input with calculation = pao; "
            "edit one of: 1 Source PAO projection input, 2 ares-pao property tasks, "
            "3 Output config, 4 Overwrite output, 5 Create PAO properties input."
        ),
    )
    screen.draw(["1. Test"])

    lines = out.getvalue().splitlines()
    error_index = next(index for index, line in enumerate(lines) if line.startswith("!!! ERROR"))
    assert lines[error_index + 1].startswith("          ")
    hint_index = next(index for index, line in enumerate(lines) if line.startswith("    HINT"))
    assert lines[hint_index + 1].startswith("         ")
    assert not lines[hint_index + 1].startswith("HINT")


@pytest.mark.parametrize(
    ("code", "prefix", "indent"),
    [
        (0, "*** WARNING ", "            "),
        (5, "!!! ERROR ", "          "),
    ],
)
def test_menu_wraps_command_diagnostic_continuations(monkeypatch, code, prefix, indent):
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(
        menu.shutil,
        "get_terminal_size",
        lambda fallback=(80, 24): os.terminal_size((40, 24)),
    )
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())

    def execute(argv):
        print(
            "arestools: " + "long diagnostic text " * 5,
            file=sys.stderr,
        )
        return code

    menu._execute(menu.MenuContext(execute=execute, screen=menu._Screen()), ["--version"])

    lines = err.getvalue().splitlines()
    index = next(index for index, line in enumerate(lines) if line.startswith(prefix))
    assert lines[index + 1].startswith(indent)
    assert not lines[index + 1].startswith(prefix.strip())


@pytest.mark.parametrize(
    "env",
    [
        {"NO_COLOR": "1"},
        {"TERM": "dumb"},
        {"CLICOLOR": "0"},
    ],
)
def test_menu_disables_color_from_environment(monkeypatch, env):
    for key in ("NO_COLOR", "TERM", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())
    for key, value in env.items():
        monkeypatch.setenv(key, value)

    def execute(argv):
        print("arestools: boom", file=sys.stderr)
        return 5

    ctx = menu.MenuContext(execute=execute, screen=menu._Screen())
    menu._execute(ctx, ["config", "init"])

    assert "\033[" not in out.getvalue()
    assert "\033[" not in err.getvalue()
    assert "arestools: boom" in err.getvalue()


def test_menu_validation_error_is_red_in_tty(monkeypatch):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())

    screen = menu._Screen()
    screen.error("K-points are not set.", hint="choose option 3 (K-points).")
    screen.draw(["1. Test"])

    output = out.getvalue()
    assert "\033[31m!!! ERROR K-points are not set." in output
    assert "\033[31m    HINT choose option 3 (K-points)." in output


def test_menu_config_init_validation_error_is_form_managed(monkeypatch, capsys):
    responses = iter(["1", "7", "3", "gamma", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    captured = capsys.readouterr()
    assert "!!! ERROR K-points are not set." in captured.out
    assert "    HINT choose option 3 (K-points)." in captured.out
    assert captured.out.count("!!! ERROR K-points are not set.") == 1


def test_menu_nscf_missing_kpoint_notice(monkeypatch, capsys, tmp_path):
    source = tmp_path / "scf.toml"
    source.write_text(
        SCF_INPUT.read_text(encoding="utf-8").split("[kpoints]")[0],
        encoding="utf-8",
    )
    responses = iter(["2", "1", "2", str(source), "8", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "!!! ERROR K-points are not set." in output
    assert "    HINT choose option 3 (K-points)." in output


def test_menu_pao_properties_rejects_scf_source(monkeypatch, capsys):
    responses = iter(["2", "4", "1", str(SCF_INPUT), "2", "1", "6", "0", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0, preflight=main) == 0

    captured = capsys.readouterr()
    assert "PAO properties require an input with a PAO assembly model" in captured.err
    assert "edit option 1 (Source PAO projection input)" in captured.err


def test_menu_config_apply_missing_fragment_notice(monkeypatch, capsys):
    responses = iter(["11", "2", "5", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "!!! ERROR Fragment file is not set." in output
    assert "    HINT choose option 2 (Fragment file)." in output


def test_menu_structure_fix_missing_atoms_notice(monkeypatch, capsys, tmp_path):
    source = tmp_path / "ares.cell"
    source.write_bytes(
        (
            Path(__file__).parent / "fixtures" / "structures" / "valid" / "direct_with_flags.cell"
        ).read_bytes()
    )
    responses = iter(["4", "1", str(source), "3", "5", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "!!! ERROR Atoms are not set." in output
    assert "    HINT choose option 1 (Atoms)." in output


def test_menu_cell_constraints_wrong_task_notice(monkeypatch, capsys):
    responses = iter(["1", "4", "6", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "!!! ERROR Cell constraints are only used by vc-relax" in output
    assert "    HINT go back and set option 1 (Task) to vc-relax." in output


def test_menu_warning_uses_warning_prefix(monkeypatch, capsys):
    def execute(argv):
        print("arestools: warn", file=sys.stderr)
        print("Hint: check the input", file=sys.stderr)
        return 0

    ctx = menu.MenuContext(execute=execute, screen=menu._Screen())
    menu._execute(ctx, ["--version"])

    captured = capsys.readouterr()
    assert ">>> arestools --version" in captured.out
    assert "*** WARNING arestools: warn" in captured.err
    assert "    HINT check the input" in captured.err


@pytest.mark.parametrize(
    ("code", "prefix", "color"),
    [
        (5, "!!! ERROR", "31"),
        (0, "*** WARNING", "33"),
    ],
)
def test_menu_hint_uses_diagnostic_color(monkeypatch, code, prefix, color):
    for key in ("NO_COLOR", "CLICOLOR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")
    out = _TtyBuffer()
    err = _TtyBuffer()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    monkeypatch.setattr(sys, "stdin", _TtyInput())

    def execute(argv):
        print("arestools: diagnostic", file=sys.stderr)
        print("Hint: fix the input", file=sys.stderr)
        return code

    ctx = menu.MenuContext(execute=execute, screen=menu._Screen())
    menu._execute(ctx, ["--version"])

    diagnostics = err.getvalue()
    assert f"\033[{color}m{prefix} arestools: diagnostic" in diagnostics
    assert f"\033[{color}m    HINT fix the input" in diagnostics


def test_menu_command_hint_names_current_form_options(monkeypatch, capsys):
    responses = iter(["1", "3", "2", "2 2 2", "", "5", "output.toml", "7", "y", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    def execute(argv):
        print("arestools: output file already exists: output.toml", file=sys.stderr)
        print("Hint: choose a different path or pass --force to replace it", file=sys.stderr)
        return 5

    assert menu.run(execute) == 0

    assert (
        "    HINT choose option 5 (Output path) or option 6 (Overwrite output), "
        "or pass --force to replace it" in capsys.readouterr().err
    )


def test_menu_cli_hint_names_matching_option(monkeypatch, capsys):
    screen = menu._Screen()
    screen.set_menu_options(
        [
            (1, "Source config (default scf.toml)"),
            (2, "Output config"),
            (3, "Overwrite output"),
        ]
    )

    def execute(argv):
        print("arestools: bad output", file=sys.stderr)
        print("Hint: choose a different --output path", file=sys.stderr)
        return 5

    menu._execute(menu.MenuContext(execute=execute, screen=screen), ["nscf", "--from", "scf.toml"])

    assert (
        "    HINT choose a different --output path; edit option 2 (Output config)."
        in capsys.readouterr().err
    )


def test_menu_cli_hint_falls_back_to_numbered_options(monkeypatch, capsys):
    screen = menu._Screen()
    screen.set_menu_options([(1, "Alpha"), (2, "Beta")])

    def execute(argv):
        print("arestools: unusual failure", file=sys.stderr)
        print("Hint: do something unusual", file=sys.stderr)
        return 5

    menu._execute(menu.MenuContext(execute=execute, screen=screen), ["--version"])

    assert "    HINT do something unusual; edit one of: 1 Alpha, 2 Beta." in capsys.readouterr().err


def test_menu_cli_hint_can_point_to_parent_menu_option(monkeypatch, capsys):
    screen = menu._Screen()
    screen.set_menu_options(
        [
            (1, "Supercell repeats (NX NY NZ; e.g. 2 2 1)"),
            (2, "Output structure (ares.cell)"),
            (3, "Overwrite output"),
        ]
    )
    screen.set_parent_options([(1, "Structure file")])

    def execute(argv):
        print("arestools: structure file is invalid", file=sys.stderr)
        print("Hint: ares.cell line 1: missing title", file=sys.stderr)
        return 5

    menu._execute(menu.MenuContext(execute=execute, screen=screen), ["structure", "supercell"])

    assert (
        "    HINT ares.cell line 1: missing title; edit option 1 (Structure file)."
        in capsys.readouterr().err
    )


def test_menu_kpoint_pbc_summary_explains_periodicity():
    draft = menu.KPointDraft(mode="line", auto_path=True, npoints="20", pbc="1 1 0")

    assert draft.summary() == "line auto-path npoints=20 pbc=1 1 0 (a, b periodic; c isolated)"


def test_structure_operation_default_output_names():
    draft = menu.StructureDraft()

    assert draft.supercell.output == "supercell.cell"
    assert draft.fix.output == "fix.cell"
    assert draft.vacuum.output == "vacuum.cell"
    assert draft.center.output == "center.cell"


def test_menu_kpoint_auto_path_explains_pbc(monkeypatch, capsys):
    responses = iter(["1", "3", "line", "1", "", "", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    captured = capsys.readouterr()
    assert "Path source" in captured.out
    assert captured.out.index("Path source") < captured.out.index("Points per segment")
    assert "1=auto 2=text 3=file" in captured.out
    assert "text: enter labeled nodes here" in captured.out
    assert "file: read nodes from a file" in captured.out
    assert "auto: ASE default high-symmetry path" in captured.out
    assert "PBC (periodic boundary conditions" in captured.out
    assert "examples:" in captured.out
    assert "3D: 1 1 1" in captured.out
    assert "2D sheet: 1 1 0" in captured.out
    assert "1D chain: 1 0 0" in captured.out
    assert "Enter PX PY PZ [1 1 1]:" in captured.out
    assert "pbc=1 1 1 (a, b, c periodic)" in captured.out


def test_menu_kpoint_shift_validation(monkeypatch):
    from ares_tools.cli.menu.actions_config import _edit_kpoints

    spacing = menu.KPointDraft()
    responses = iter(["spacing", "0.2", "0.5 0 0", "0 1 0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    _edit_kpoints(spacing)

    assert (spacing.spacing, spacing.shift) == ("0.2", "0 1 0")

    reduced = menu.KPointDraft()
    responses = iter(["reduced", "1,0,0;0,1,0;0,0,1", "0.25 0 0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    _edit_kpoints(reduced)

    assert reduced.shift == "0.25 0.0 0.0"


def test_menu_advanced_dftu_form_does_not_crash(monkeypatch, capsys):
    responses = iter(["1", "4", "4", "", "", "", "", "", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    captured = capsys.readouterr()
    assert "DFT+U formulation" in captured.out


def test_menu_invalid_selection(monkeypatch, capsys):
    responses = iter(["99", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(argv) or 0) == 0

    captured = capsys.readouterr()
    assert calls == []
    assert "Invalid selection" in captured.out


def test_menu_eof(monkeypatch):
    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert menu.run(lambda argv: 0) == 0


def test_menu_fixed_help_hint_is_printed_once(monkeypatch, capsys):
    responses = iter(["1", "3", "2", "2 2 2", "", "5", "scf.toml", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    hint = "Shortcuts: :b back, :q quit"
    assert output.count(hint) == 1
    assert output.index(hint) < output.index("arestools menu")


def test_menu_back_at_field_prompt_returns_to_form(monkeypatch, capsys):
    responses = iter(["2", "1", "2", ":b", "0", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert calls == []
    prompt_at = output.index("Source SCF input (required):")
    assert "Source SCF  = not set (required)" in output[prompt_at:]


def test_menu_back_discards_partial_kpoint_edit(monkeypatch, capsys):
    responses = iter(["1", "3", "line", ":b", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    path_prompt_at = output.index("Path source")
    assert "3. K-points (required)" in output[path_prompt_at:]


def test_menu_back_from_advanced_submenu(monkeypatch, capsys):
    responses = iter(["1", "4", "1", "2", ":b", "0", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    back_at = output.index("LSPINORB (spin-orbit coupling)?")
    assert "SCF/relax input generation > Advanced" in output[back_at:]
    assert "Advanced  = -" in output[back_at:]


def test_menu_back_at_form_select_returns_to_parent(monkeypatch, capsys):
    responses = iter(["2", "1", ":b", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert calls == []
    assert output.rindex("NSCF / PAO input generation") > output.rindex("Fixed-potential input")


def test_menu_back_cancels_command_confirmation(monkeypatch, capsys):
    responses = iter(
        ["2", "1", "2", str(SCF_INPUT), *_nscf_line_kpoints(), "8", ":b", "0", "0", "0"]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert calls == []
    assert "Run this command? [Y/n]" in output


def test_menu_back_from_structure_file_prompt(monkeypatch, capsys):
    responses = iter(["4", "1", ":b", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    back_at = output.index("Structure file (ares.cell) [ares.cell]:")
    assert "1. Structure file (ares.cell)" in output[back_at:]


def test_menu_q_at_field_prompt_quits(monkeypatch, capsys):
    responses = iter(["1", "3", ":q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "K-point mode" in output


def test_menu_back_at_root_exits(monkeypatch):
    responses = iter([":b"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0


def test_unknown_argument_returns_usage_error(capsys):
    assert main(["--does-not-exist"]) == EXIT_USAGE
    captured = capsys.readouterr()
    assert "usage: arestools" in captured.err
    assert captured.out == ""


@pytest.mark.parametrize(
    ("error_type", "expected"),
    [
        (AresToolsError, EXIT_INTERNAL),
        (UsageError, EXIT_USAGE),
        (InputError, EXIT_INPUT),
        (ArtifactError, EXIT_ARTIFACT),
        (FileIOError, EXIT_IO),
        (OptionalDependencyError, EXIT_OPTIONAL_DEPENDENCY),
    ],
)
def test_cli_maps_project_errors(error_type, expected, monkeypatch, capsys):
    def handler(args):
        raise error_type("boom", hint="fix it")

    def register(subparsers):
        parser = subparsers.add_parser("fail")
        parser.set_defaults(handler=handler)

    monkeypatch.setattr(cli_main, "_register_subcommands", register)
    assert main(["fail"]) == expected
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "arestools: boom" in captured.err
    assert "Hint: fix it" in captured.err


def test_unexpected_exception_propagates(monkeypatch):
    def handler(args):
        raise RuntimeError("boom")

    def register(subparsers):
        parser = subparsers.add_parser("boom")
        parser.set_defaults(handler=handler)

    monkeypatch.setattr(cli_main, "_register_subcommands", register)
    with pytest.raises(RuntimeError, match="boom"):
        main(["boom"])


def test_run_location_options_defaults():
    parser = argparse.ArgumentParser()
    cli_main.add_run_location_options(parser)

    args = parser.parse_args([])
    assert args.dir == "."
    assert args.config is None
    assert args.prefix is None
    assert args.outdir is None


def test_run_location_options_overrides():
    parser = argparse.ArgumentParser()
    cli_main.add_run_location_options(parser)

    args = parser.parse_args(
        ["--dir", "run", "--config", "custom.toml", "--prefix", "p", "--outdir", "out"]
    )
    assert args.dir == "run"
    assert args.config == "custom.toml"
    assert args.prefix == "p"
    assert args.outdir == "out"
