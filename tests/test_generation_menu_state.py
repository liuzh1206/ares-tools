"""Menu tests for source-state parsing in input-generation forms."""

from __future__ import annotations

from pathlib import Path

from ares_tools.cli import menu
from ares_tools.cli.menu.actions_pao import _sync_pao_model_source
from ares_tools.cli.menu.engine import MenuContext
from ares_tools.cli.menu.state import PaoDraft, PaoModelDraft

SCF = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"

_PAO_BLOCK = """
[pao]
pao_basis = "upf"
pao_threshold = 0.9
pao_shift = "none"
pao_nspinor = 2
pao_interp = false
pao_acbn0 = true
pao_acbn0_max_iter = 3
pao_acbn0_restart = "save"
pao_acbn0_restart_dir = "restart"
pao_eacbn0 = true
pao_eacbn0_max_iter = 7
pao_eacbn0_v_cutoff = 2.5
pao_eacbn0_pairs = "pairs.txt"
pao_hubbard_card = true
"""

_OPTICS_BLOCK = """
[optics]
omega_max = 1.5
npoints = 800
broadening = 0.01
"""


def _source_with_pao(tmp_path: Path) -> Path:
    source = tmp_path / "source.toml"
    source.write_text(
        SCF.read_text(encoding="utf-8") + _PAO_BLOCK + _OPTICS_BLOCK,
        encoding="utf-8",
    )
    return source


def test_menu_nscf_attach_pao_reads_source_pao_settings(monkeypatch, capsys, tmp_path):
    source = _source_with_pao(tmp_path)
    responses = iter(["2", "1", "2", str(source), "7", "y", "9", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "Input     = calculation=(unset), prefix=ares" in output
    assert (
        "PAO         = basis=upf, threshold=0.9, shift=none, nspinor=2, interp=no, acbn0=yes"
    ) in output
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
            "--attach-pao",
            "--pao-basis",
            "upf",
            "--pao-threshold",
            "0.9",
            "--pao-shift",
            "none",
            "--pao-nspinor",
            "2",
            "--pao-acbn0",
            "--pao-acbn0-max-iter",
            "3",
            "--pao-acbn0-restart",
            "save",
            "--pao-acbn0-restart-dir",
            str(tmp_path / "restart"),
            "--pao-eacbn0",
            "--pao-eacbn0-max-iter",
            "7",
            "--pao-eacbn0-v-cutoff",
            "2.5",
            "--pao-eacbn0-pairs",
            str(tmp_path / "pairs.txt"),
            "--pao-hubbard-card",
        )
    ]


def test_menu_nscf_optics_reads_source_optics(monkeypatch, capsys, tmp_path):
    source = _source_with_pao(tmp_path)
    responses = iter(["2", "1", "1", "optics", "2", str(source), "8", "y"])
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


def test_menu_pao_projection_reads_source_pao_settings(monkeypatch, capsys, tmp_path):
    source = _source_with_pao(tmp_path)
    responses = iter(["2", "2", "1", str(source), "6", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))
    calls = []

    assert menu.run(lambda argv: calls.append(tuple(argv)) or 0) == 0

    output = capsys.readouterr().out
    assert "PAO        = basis=upf, threshold=0.9, shift=none" in output
    assert calls == [
        (
            "pao",
            "projection",
            "--from",
            str(source),
            "-o",
            "pao_projection.toml",
            "--nbnd",
            "8",
            "--pao-basis",
            "upf",
            "--pao-threshold",
            "0.9",
            "--pao-shift",
            "none",
            "--pao-nspinor",
            "2",
        )
    ]


def test_menu_pao_properties_shows_source_state(monkeypatch, capsys, tmp_path):
    source = tmp_path / "projection.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "workflow"\noutdir = "."\n'
        '[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    responses = iter(["2", "4", "1", str(source), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Input     = calculation=pao, prefix=workflow, outdir=." in output
    assert "snapshot-layered" in output
    assert "PAO model  = basis=upf, threshold=0.95, shift=overlap" in output


def test_menu_epc_input_shows_source_state(monkeypatch, capsys):
    responses = iter(["3", "1", str(SCF), "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(responses))

    assert menu.run(lambda argv: 0) == 0

    output = capsys.readouterr().out
    assert "Input     = calculation=(unset), prefix=ares" in output


def test_manually_edited_pao_settings_survive_source_change(tmp_path):
    source = _source_with_pao(tmp_path)
    ctx = MenuContext(execute=lambda argv: 0)
    touched = ctx.field_touched.setdefault("Create PAO projection input", set())
    touched.add("PAO projection settings")
    draft = PaoModelDraft(source=str(source), pao=PaoDraft(basis="generated"))

    _sync_pao_model_source(draft, ctx, "projection")

    assert draft.pao.basis == "generated"
    assert draft.nbnd == "8"
    assert draft.source_summary is not None

    touched.clear()
    _sync_pao_model_source(draft, ctx, "projection")
    assert draft.pao.basis == "upf"


def test_uv_keeps_acbn0_baseline_when_source_has_no_pao(tmp_path):
    ctx = MenuContext(execute=lambda argv: 0)
    draft = PaoModelDraft(source=str(SCF))

    _sync_pao_model_source(draft, ctx, "uv")

    assert draft.pao.acbn0 is True
    assert draft.pao.basis == "auto"
    assert draft.nbnd == "8"
