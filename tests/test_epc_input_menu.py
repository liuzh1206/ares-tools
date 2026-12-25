"""Menu tests for the top-level EPC input generation form."""

from __future__ import annotations

from pathlib import Path

from ares_tools.cli import menu

SCF = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


def test_menu_epc_input_generation_form(monkeypatch, capsys):
    responses = iter(["10", "1", str(SCF), "5", "2 2 2", "9", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "epc",
            "input",
            "--calc-type",
            "phonon",
            "--from",
            str(SCF),
            "--calc-method",
            "nondiagonal",
            "--calc-run",
            "preprocess",
            "--qmesh",
            "2",
            "2",
            "2",
        )
    ]
    assert "ARES-EPC input generation" in capsys.readouterr().out


def test_menu_epc_input_uses_dry_run_preflight(monkeypatch, capsys):
    responses = iter(["10", "1", str(SCF), "5", "2 2 2", "9", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    preflight_calls = []
    execute_calls = []

    def preflight(argv):
        preflight_calls.append(tuple(argv))
        return 0

    def execute(argv):
        execute_calls.append(tuple(argv))
        return 0

    assert menu.run(execute, preflight=preflight) == 0

    assert preflight_calls == [
        (
            "epc",
            "input",
            "--calc-type",
            "phonon",
            "--from",
            str(SCF),
            "--calc-method",
            "nondiagonal",
            "--calc-run",
            "preprocess",
            "--qmesh",
            "2",
            "2",
            "2",
            "--dry-run",
        )
    ]
    assert execute_calls == [
        (
            "epc",
            "input",
            "--calc-type",
            "phonon",
            "--from",
            str(SCF),
            "--calc-method",
            "nondiagonal",
            "--calc-run",
            "preprocess",
            "--qmesh",
            "2",
            "2",
            "2",
        )
    ]


def test_menu_epc_input_allows_default_source(monkeypatch, capsys):
    responses = iter(["10", "5", "2 2 2", "9", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "epc",
            "input",
            "--calc-type",
            "phonon",
            "--calc-method",
            "nondiagonal",
            "--calc-run",
            "preprocess",
            "--qmesh",
            "2",
            "2",
            "2",
        )
    ]
