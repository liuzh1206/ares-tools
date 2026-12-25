"""Menu tests for the optics, PAO, and EPC result forms."""

from __future__ import annotations

from pathlib import Path

from ares_tools.cli import menu

FIXTURES = Path(__file__).parent / "fixtures"
OPTICS = FIXTURES / "optics" / "si2.optics.dat"
PAO_EPS = FIXTURES / "pao" / "workflow.pao.eps.dat"
EPC_PHONON = FIXTURES / "epc" / "phonon_spectrum.dat"


def test_menu_lists_other_results_after_existing_items(monkeypatch, capsys):
    responses = iter(["11", "0", "0"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "9. Help" in output
    assert "10. Version" in output
    assert "11. Other results" in output


def test_menu_optics_extract_form(monkeypatch, capsys):
    responses = iter(["11", "1", "5", str(OPTICS), "9"])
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


def test_menu_pao_extract_form_carries_kind(monkeypatch, capsys):
    responses = iter(["11", "3", "5", str(PAO_EPS), "6", "eps", "10"])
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
    responses = iter(["11", "5", "2", str(EPC_PHONON), "7"])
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
    responses = iter(["11", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix    = si2" in capsys.readouterr().out


def test_menu_optics_plot_form_carries_component_and_part(monkeypatch, capsys):
    responses = iter(
        [
            "11",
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
