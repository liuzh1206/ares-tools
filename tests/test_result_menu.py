"""Menu tests for the optics, PAO, and EPC result forms."""

from __future__ import annotations

from pathlib import Path

from ares_tools.cli import menu

FIXTURES = Path(__file__).parent / "fixtures"
OPTICS = FIXTURES / "optics" / "si2.optics.dat"
PAO_EPS = FIXTURES / "pao" / "workflow.pao.eps.dat"
EPC_PHONON = FIXTURES / "epc" / "phonon_spectrum.dat"


def test_menu_lists_result_entries(monkeypatch, capsys):
    responses = iter(["2", "0", "8", "0", "10", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "2. NSCF / PAO input generation" in output
    assert "1. Fixed-potential input (NSCF/bands/DOS/PDOS/optics)" in output
    assert "2. Generate PAO projection input" in output
    assert "3. Generate PAO U/V solve input" in output
    assert "4. Generate PAO properties input" in output
    assert "3. ARES-EPC input generation" in output
    assert "8. PAO results extraction / plotting" in output
    assert "9. Optics extraction / plotting" in output
    assert "10. ARES-EPC results" in output
    assert "11. Configuration check / apply" in output
    assert "12. Help" in output
    assert "13. Version" in output
    assert "1. PAO result extraction" in output
    assert "2. PAO result plot" in output
    assert "1. EPC result extraction" in output


def test_menu_optics_extract_form(monkeypatch, capsys):
    responses = iter(["9", "1", "5", str(OPTICS), "9"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "optics",
            "extract",
            "--dir",
            ".",
            "--file",
            str(OPTICS),
            "--format",
            "csv",
        )
    ]


def test_menu_optics_extract_dat_format(monkeypatch, capsys):
    responses = iter(["9", "1", "6", "dat", "9"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [("optics", "extract", "--dir", ".", "--format", "dat")]


def test_menu_pao_extract_form_carries_kind(monkeypatch, capsys):
    responses = iter(["8", "1", "5", str(PAO_EPS), "6", "eps", "10"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "pao",
            "extract",
            "--dir",
            ".",
            "--file",
            str(PAO_EPS),
            "--kind",
            "eps",
            "--format",
            "csv",
        )
    ]


def test_menu_epc_extract_form(monkeypatch, capsys):
    responses = iter(["10", "1", "2", str(EPC_PHONON), "7"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "epc",
            "extract",
            "--dir",
            ".",
            "--file",
            str(EPC_PHONON),
            "--kind",
            "phonon-spectrum",
            "--format",
            "csv",
        )
    ]


def test_menu_optics_plot_autofills_prefix_from_directory(monkeypatch, capsys, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "si2.optics.dat").write_text("data", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    responses = iter(["9", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix    = si2" in capsys.readouterr().out


def test_menu_pao_plot_autofills_prefix_from_directory(monkeypatch, capsys, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "workflow.pao.eps.dat").write_text("data", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    responses = iter(["8", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix    = workflow" in capsys.readouterr().out


def test_menu_pao_plot_form_carries_selectors(monkeypatch, capsys):
    responses = iter(
        [
            "8",
            "2",
            "6",
            "cond",
            "7",
            "xx",
            "9",
            "sigma_xx",
            "10",
            "300",
            "11",
            "-0.1",
            "12",
            "0",
            "13",
            "SHC_EVEN_xxx",
            "17",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "pao",
            "plot",
            "--dir",
            ".",
            "--kind",
            "cond",
            "--component",
            "xx",
            "--part",
            "both",
            "--column",
            "sigma_xx",
            "--temperature",
            "300.0",
            "--mu",
            "-0.1",
            "--spin",
            "0",
            "--label",
            "SHC_EVEN_xxx",
        )
    ]


def test_menu_optics_plot_form_carries_component_and_part(monkeypatch, capsys):
    responses = iter(
        [
            "9",
            "2",
            "5",
            str(OPTICS),
            "6",
            "xx",
            "7",
            "real",
            "8",
            "optics.png",
            "9",
            "n",
            "10",
            "n",
            "11",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "optics",
            "plot",
            "--dir",
            ".",
            "--file",
            str(OPTICS),
            "--component",
            "xx",
            "--part",
            "real",
            "-o",
            "optics.png",
        )
    ]
