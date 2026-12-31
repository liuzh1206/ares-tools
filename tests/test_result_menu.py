"""Menu tests for the optics, PAO, and EPC result forms."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.cli import menu
from ares_tools.cli.menu.actions_results import _sync_result_kinds
from ares_tools.cli.menu.state import OtherResultsDraft, _parse_kind_selection

FIXTURES = Path(__file__).parent / "fixtures"
BANDS_RUN = FIXTURES / "ares_runs" / "bands_si_gamma"
PDOS_RUN = FIXTURES / "ares_runs" / "pdos_si_gamma"
OPTICS = FIXTURES / "optics" / "si2.optics.dat"
PAO_EPS = FIXTURES / "pao" / "workflow.pao.eps.dat"
EPC_PHONON = FIXTURES / "epc" / "phonon_spectrum.dat"
EPC_RUN = FIXTURES / "epc"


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
    responses = iter(["10", "1", "3", str(EPC_PHONON), "8"])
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

    assert "Prefix override = si2" in capsys.readouterr().out


def test_menu_pao_plot_autofills_prefix_from_directory(monkeypatch, capsys, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "workflow.pao.eps.dat").write_text("data", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    responses = iter(["8", "2", "1", "out", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    assert "Prefix override = workflow" in capsys.readouterr().out


def test_menu_pao_plot_config_follows_input_outdir(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    config = run / "pao.toml"
    config.write_text(
        '[control]\nprefix = "workflow"\noutdir = "results"\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    responses = iter(["8", "2", "2", str(config), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Run dir   = ." in output
    assert f"Outdir    = {(run / 'results').resolve()}" in output
    assert "prefix=workflow, outdir=results" in output


def test_menu_pao_plot_keeps_manually_set_outdir(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    config = run / "pao.toml"
    config.write_text(
        '[control]\nprefix = "workflow"\noutdir = "results"\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    responses = iter(["8", "2", "4", "custom", "2", str(config), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Run dir   = ." in output
    assert "Outdir    = custom" in output
    assert f"Outdir    = {(run / 'results').resolve()}" not in output


def test_menu_pao_plot_config_outdir_does_not_emit_outdir_flag(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    config = run / "pao.toml"
    config.write_text(
        '[control]\nprefix = "workflow"\noutdir = "results"\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    calls = []
    responses = iter(["8", "2", "2", str(config), "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Run dir   = ." in output
    assert f"Outdir    = {(run / 'results').resolve()}" in output
    assert len(calls) == 1
    assert "--outdir" not in calls[0]


def test_menu_pao_plot_manual_outdir_emits_outdir_flag(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    config = run / "pao.toml"
    config.write_text(
        '[control]\nprefix = "workflow"\noutdir = "results"\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    calls = []
    responses = iter(["8", "2", "2", str(config), "4", "custom", "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Run dir   = ." in output
    assert "Outdir    = custom" in output
    assert len(calls) == 1
    assert "--outdir" in calls[0]
    assert calls[0][calls[0].index("--outdir") + 1] == "custom"


def test_menu_bands_extract_config_follows_input_outdir(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    responses = iter(["6", "1", "2", str(BANDS_RUN / "ares.toml"), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Run dir   = ." in output
    assert f"Outdir    = {BANDS_RUN.resolve()}" in output


def test_menu_pao_plot_form_carries_selectors(monkeypatch, capsys):
    responses = iter(
        [
            "8",
            "2",
            "6",
            "cond",
            "7",
            "xx",
            "8",
            "0",
            "12",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Component (all/xx/yy/zz/xy/xz/yz)" in output
    assert "Spin index (0/1; optional)" in output
    assert "Column (optional)" not in output
    assert "Temperature in K (optional)" not in output
    assert "Mu in table unit (optional)" not in output
    assert "Linear-response label (optional)" not in output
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
            "--spin",
            "0",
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


def _pao_optics_input(tmp_path: Path) -> Path:
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    return run


def test_menu_pao_extract_defaults_to_input_kinds(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "1", "1", str(run), "10"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Input     = calculation=(unset)" in output
    assert "Kinds     = eps, sigma, derived, jdos" in output
    assert calls == [
        (
            "pao",
            "extract",
            "--dir",
            str(run),
            "--prefix",
            "workflow",
            "--kind",
            "eps",
            "--kind",
            "sigma",
            "--kind",
            "derived",
            "--kind",
            "jdos",
            "--format",
            "csv",
        )
    ]


def test_menu_pao_extract_uses_numeric_kind_selection(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "1", "1", str(run), "6", "1,3", "10"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "  1. eps" in output
    assert "  4. jdos" in output
    assert "  1. bands" not in output
    assert calls == [
        (
            "pao",
            "extract",
            "--dir",
            str(run),
            "--prefix",
            "workflow",
            "--kind",
            "eps",
            "--kind",
            "derived",
            "--format",
            "csv",
        )
    ]


def test_menu_pao_plot_supports_numeric_range(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "2", "1", str(run), "6", "1-3", "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    assert calls == [
        (
            "pao",
            "plot",
            "--dir",
            str(run),
            "--prefix",
            "workflow",
            "--kind",
            "eps",
            "--kind",
            "sigma",
            "--kind",
            "derived",
            "--component",
            "all",
            "--part",
            "both",
        )
    ]


def test_menu_pao_plot_carries_y_scale_and_linthresh(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "2", "1", str(run), "9", "3", "10", "0.05", "14"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Y scale (linear/log/symlog)" in output
    assert "Symlog linthresh (optional; default 0.1)" in output
    assert calls == [
        (
            "pao",
            "plot",
            "--dir",
            str(run),
            "--prefix",
            "workflow",
            "--kind",
            "eps",
            "--kind",
            "sigma",
            "--kind",
            "derived",
            "--kind",
            "jdos",
            "--component",
            "all",
            "--part",
            "both",
            "--yscale",
            "symlog",
            "--linthresh",
            "0.05",
        )
    ]


def test_menu_pao_plot_eps_hides_unrelated_selector_fields(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "2", "1", str(run), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Kinds     = eps, sigma, derived, jdos" in output
    assert "Component (all/xx/yy/zz/xy/xz/yz)" in output
    assert "Part (real/imag/both)" in output
    assert "Column (optional)" not in output
    assert "Temperature in K (optional)" not in output
    assert "Mu in table unit (optional)" not in output
    assert "Spin index (0/1; optional)" not in output
    assert "Linear-response label (optional)" not in output


def test_pao_plot_selector_fields_follow_selected_kinds():
    cases = [
        (("eps",), ("component", "part", "yscale", "linthresh")),
        (("sigma",), ("component", "part", "yscale", "linthresh")),
        (("cond",), ("component", "spin")),
        (("linresp",), ("label",)),
        (("sigma-dc",), ("column", "temperature", "mu")),
        (
            ("eps", "sigma-dc"),
            ("component", "part", "yscale", "linthresh", "column", "temperature", "mu"),
        ),
        (("dos",), ()),
    ]
    for kinds, expected in cases:
        draft = OtherResultsDraft("pao", "plot", kinds=kinds)
        assert draft.plot_selector_fields() == expected

    assert OtherResultsDraft("pao", "plot", source_file="result.dat").plot_selector_fields() == (
        "component",
        "part",
        "yscale",
        "linthresh",
        "column",
        "temperature",
        "mu",
        "spin",
        "label",
    )
    assert OtherResultsDraft("optics", "plot").plot_selector_fields() == ("component", "part")
    assert OtherResultsDraft("pao", "extract", kinds=("eps",)).plot_selector_fields() == ()


def test_menu_pao_blocks_input_with_no_supported_results(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n',
        encoding="utf-8",
    )
    responses = iter(["8", "1", "1", str(run), "9", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "input enables no supported PAO results" in output
    assert calls == []


def test_menu_pao_reports_invalid_input(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text("[control\n", encoding="utf-8")
    responses = iter(["8", "1", "1", str(run), "9", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "invalid TOML" in output
    assert calls == []


def test_menu_epc_extract_uses_input_and_numeric_kinds(monkeypatch, capsys, tmp_path):
    control = tmp_path / "phonon.in"
    control.write_text(
        'calcType = "phonon"\n'
        'calcRun = "postprocess"\n'
        "calcPhononSpectrum = true\n"
        "calcPhononDos = true\n"
        "calcPhononThermal = false\n",
        encoding="utf-8",
    )
    responses = iter(["10", "1", "1", str(EPC_RUN), "2", str(control), "4", "1,2", "8"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "calcType=phonon, calcMethod=nondiagonal, calcRun=postprocess" in output
    assert calls == [
        (
            "epc",
            "extract",
            "--dir",
            str(EPC_RUN),
            "--config",
            str(control),
            "--kind",
            "phonon-spectrum",
            "--kind",
            "phonon-spectrum-connected",
            "--format",
            "csv",
        )
    ]


def test_menu_optics_blocks_input_without_optics(monkeypatch, capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text(
        '[control]\nprefix = "workflow"\noutdir = "."\n',
        encoding="utf-8",
    )
    responses = iter(["9", "1", "1", str(run), "9", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "input enables no supported optics results" in output
    assert calls == []


def test_menu_pao_extract_keeps_form_on_failure(monkeypatch, capsys, tmp_path):
    run = _pao_optics_input(tmp_path)
    responses = iter(["8", "1", "1", str(run), "6", "1,3", "10", "10"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    def execute(argv):
        calls.append(tuple(argv))
        return 1 if len(calls) == 1 else 0

    assert menu.run(execute) == 0

    expected = (
        "pao",
        "extract",
        "--dir",
        str(run),
        "--prefix",
        "workflow",
        "--kind",
        "eps",
        "--kind",
        "derived",
        "--format",
        "csv",
    )
    assert calls == [expected, expected]


def test_menu_bands_extract_uses_input_kinds(monkeypatch, capsys):
    responses = iter(["6", "1", "1", str(BANDS_RUN), "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Kinds     = bands, eigen" in output
    assert calls == [
        (
            "bands",
            "extract",
            "--dir",
            str(BANDS_RUN),
            "--prefix",
            "ares",
            "--kind",
            "bands",
            "--kind",
            "eigen",
            "--spin",
            "all",
            "--format",
            "csv",
        )
    ]


def test_menu_dos_extract_uses_input_kinds(monkeypatch, capsys):
    responses = iter(["7", "1", "1", str(PDOS_RUN), "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Kinds     = total, pdos" in output
    assert calls == [
        (
            "dos",
            "extract",
            "--dir",
            str(PDOS_RUN),
            "--kind",
            "total",
            "--kind",
            "pdos",
            "--prefix",
            "ares",
            "--spin",
            "all",
            "--format",
            "csv",
        )
    ]


def test_kind_selection_numeric_names_and_errors():
    available = ("bands", "bands-eigen", "dos", "pdos", "pdos-manifest")

    assert _parse_kind_selection("1,3", available) == ("bands", "dos")
    assert _parse_kind_selection("1-2,5", available) == (
        "bands",
        "bands-eigen",
        "pdos-manifest",
    )
    assert _parse_kind_selection("bands, eig", ("bands", "eigen", "dos")) == (
        "bands",
        "eigen",
    )
    assert _parse_kind_selection("1,1", available) == ("bands",)

    with pytest.raises(ValueError, match="1..5"):
        _parse_kind_selection("1-6", available)
    with pytest.raises(ValueError, match="ascend"):
        _parse_kind_selection("3-1", available)
    with pytest.raises(ValueError, match="ambiguous"):
        _parse_kind_selection("band", available)
    with pytest.raises(ValueError, match="invalid result kind"):
        _parse_kind_selection("unknown", available)


def test_result_kinds_reset_when_input_changes(tmp_path):
    optics = tmp_path / "optics.toml"
    optics.write_text(
        '[control]\nprefix = "a"\noutdir = "."\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    dos = tmp_path / "dos.toml"
    dos.write_text(
        '[control]\nprefix = "a"\noutdir = "."\n[pao]\npao_dos = true\n',
        encoding="utf-8",
    )
    draft = OtherResultsDraft("pao", "extract", directory=str(tmp_path), config=str(optics))

    _sync_result_kinds(draft, "pao", "extract")
    assert draft.input_derived is True
    assert draft.available == ("eps", "sigma", "derived", "jdos")
    assert draft.kinds == ("eps", "sigma", "derived", "jdos")

    draft.kinds = ("eps",)
    _sync_result_kinds(draft, "pao", "extract")
    assert draft.kinds == ("eps",)

    draft.config = str(dos)
    _sync_result_kinds(draft, "pao", "extract")
    assert draft.available == ("dos", "pdos", "pdos-manifest")
    assert draft.kinds == ("dos", "pdos", "pdos-manifest")

    draft.source_file = "result.dat"
    _sync_result_kinds(draft, "pao", "extract")
    assert draft.input_derived is False
    assert draft.kinds == ("bands",)


def test_pao_plot_y_scale_resets_when_no_optical_kind_remains(tmp_path):
    optics = tmp_path / "optics.toml"
    optics.write_text(
        '[control]\nprefix = "a"\noutdir = "."\n[pao]\npao_optics = true\n',
        encoding="utf-8",
    )
    dos = tmp_path / "dos.toml"
    dos.write_text(
        '[control]\nprefix = "a"\noutdir = "."\n[pao]\npao_dos = true\n',
        encoding="utf-8",
    )
    draft = OtherResultsDraft("pao", "plot", directory=str(tmp_path), config=str(optics))

    _sync_result_kinds(draft, "pao", "plot")
    draft.yscale = "symlog"
    draft.linthresh = "0.05"
    _sync_result_kinds(draft, "pao", "plot")
    assert draft.yscale == "symlog"
    assert draft.linthresh == "0.05"

    draft.config = str(dos)
    _sync_result_kinds(draft, "pao", "plot")
    assert draft.yscale == "linear"
    assert draft.linthresh is None


def test_sync_prefix_autofills_outdir_without_config(tmp_path):
    from ares_tools.cli.menu.actions_results import _sync_prefix
    from ares_tools.cli.menu.engine import MenuContext
    from ares_tools.cli.menu.state import OtherResultsDraft

    out = tmp_path / "out"
    out.mkdir()
    (out / "si2.optics.dat").write_text("data", encoding="utf-8")
    draft = OtherResultsDraft(family="optics", action="plot", directory=str(out))
    ctx = MenuContext(execute=lambda argv: 0)
    _sync_prefix(draft, ctx, "Optics plot")
    assert draft.prefix == "si2"
    assert draft.outdir == str(out)


def test_summary_touched_keys_match_wide_and_fermi_fields(monkeypatch):
    from ares_tools.cli.menu import formatting
    from ares_tools.cli.menu.state import BandsExtractDraft, DosExtractDraft

    monkeypatch.setattr(formatting, "_color_enabled", lambda stream: True)
    token = formatting._ACTIVE_TOUCHED.set({"Wide table output", "Subtract scalar Fermi energy"})
    try:
        for draft in (BandsExtractDraft(), DosExtractDraft()):
            lines = draft.header_lines()
            assert any("Wide" in line and "\033[32m" in line for line in lines)
            assert any("Fermi" in line and "\033[32m" in line for line in lines)
    finally:
        formatting._ACTIVE_TOUCHED.reset(token)


def test_format_number_preserves_float_precision():
    from ares_tools.cli.menu.actions_nscf import _format_number

    assert _format_number(0.3333333333333333) == "0.3333333333333333"
