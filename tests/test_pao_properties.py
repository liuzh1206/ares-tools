"""Tests for the PAO projection, U/V solve and ares-pao property stages."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.ares.pao import validate_pao_model_intent
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, InputError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


def _projection(tmp_path: Path) -> Path:
    output = tmp_path / "projection-input.toml"
    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    return output


def test_pao_projection_generates_from_scf(tmp_path):
    output = tmp_path / "projection.toml"

    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    raw = output.read_text(encoding="utf-8")
    assert "PAOMOD = 1" in raw
    assert "PAOBAS = 1" in raw
    document = config.load(output)
    pao = document["pao"]
    assert document["control"]["calculation"] == "pao"
    assert pao["pao_mode"] == "run"
    assert pao["pao_basis"] == "upf"
    assert pao["pao_interp"] is True
    assert not any(key.startswith(("pao_acbn0", "pao_eacbn0", "pao_hk", "pao_dos")) for key in pao)


def test_pao_projection_rejects_uv_and_property_fields(tmp_path):
    with pytest.raises(InputError, match="use pao uv"):
        config.derive_config(
            source_path=SCF_INPUT,
            task="pao",
            output_path=tmp_path / "projection.toml",
            pao_options={"pao_acbn0": True},
            pao_intent="projection",
        )
    with pytest.raises(InputError, match="cannot contain property tasks"):
        validate_pao_model_intent({"pao_mode": "run", "pao_hk": True}, "projection")


def test_pao_uv_requires_u_v_fields(tmp_path):
    with pytest.raises(InputError, match="requires pao_acbn0"):
        config.derive_config(
            source_path=SCF_INPUT,
            task="pao",
            output_path=tmp_path / "pao_uv.toml",
            pao_options={"pao_interp": True},
            pao_intent="uv",
        )


def test_pao_uv_generates_u_v_stage(tmp_path):
    output = tmp_path / "pao_uv.toml"

    assert (
        main(
            [
                "pao",
                "uv",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "--pao-acbn0",
                "--pao-eacbn0",
                "--pao-eacbn0-v-cutoff",
                "2.6",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_mode"] == "run"
    assert pao["pao_acbn0"] is True
    assert pao["pao_eacbn0"] is True
    assert pao["pao_eacbn0_v_cutoff"] == pytest.approx(2.6)
    assert pao["pao_interp"] is True


def test_pao_uv_rejects_property_tasks():
    with pytest.raises(InputError, match="cannot contain property tasks"):
        validate_pao_model_intent({"pao_mode": "run", "pao_acbn0": True, "pao_hk": True}, "uv")


def test_pao_properties_reads_projection_input(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-hk",
                "--pao-dos",
                "--pao-dos-grid",
                "2",
                "2",
                "3",
                "--pao-dos-energy",
                "-10",
                "2",
                "101",
                "--pao-temperature-k",
                "300",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    raw = output.read_text(encoding="utf-8")
    assert "PAOMOD = 2" in raw
    assert "PAOHK = true" in raw
    assert "PAOACB" not in raw
    document = config.load(output)
    pao = document["pao"]
    assert document["control"]["calculation"] == "pao"
    assert pao["pao_mode"] == "files"
    assert pao["pao_hk"] is True
    assert pao["pao_dos"] is True
    assert pao["pao_dos_grid"] == [2, 2, 3]
    assert pao["pao_dos_energy"] == pytest.approx([-10.0, 2.0, 101.0])
    assert pao["pao_temperature_k"] == pytest.approx(300.0)
    assert "pao_basis" not in pao


def test_pao_properties_need_a_property_task(tmp_path):
    projection = _projection(tmp_path)
    with pytest.raises(InputError, match="at least one property task"):
        config.generate_pao_config(
            source_path=projection,
            output_path=tmp_path / "pao_properties.toml",
        )


def test_pao_properties_require_projection_input(tmp_path):
    with pytest.raises(InputError, match="calculation = pao"):
        config.generate_pao_config(
            source_path=SCF_INPUT,
            output_path=tmp_path / "pao_properties.toml",
        )


def test_pao_properties_accept_core_direct_flags(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-fermi-surface",
                "0.1",
                "0.2",
                "--pao-topology",
                "--pao-topology-mode",
                "weyl",
                "--pao-topology-grid",
                "4",
                "4",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_fermi_surface"] == pytest.approx([0.1, 0.2])
    assert pao["pao_topology"] is True
    assert pao["pao_topology_mode"] == "weyl"
    assert pao["pao_topology_grid"] == [4, 4]


def test_pao_properties_rebase_direct_paths(tmp_path, monkeypatch):
    projection = _projection(tmp_path)
    (tmp_path / "kpath.dat").write_text("2\n0 0 0 1\n0.5 0 0 1\n", encoding="utf-8")
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    output = output_dir / "pao_properties.toml"
    monkeypatch.chdir(tmp_path)

    config.generate_pao_config(
        source_path=projection,
        overrides={"pao_pbands": "kpath.dat"},
        output_path=output,
    )

    assert config.load(output)["pao"]["pao_pbands"] == "../kpath.dat"


def test_pao_properties_do_not_accept_program_target(tmp_path, capsys):
    projection = _projection(tmp_path)
    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--program",
                "ares",
                "-o",
                str(tmp_path / "out.toml"),
            ]
        )
        != 0
    )
    assert "unrecognized arguments: --program" in capsys.readouterr().err


def test_cli_pao_properties_reports_missing_projection(tmp_path, capsys):
    source = tmp_path / "not-pao.toml"
    source.write_text(SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8")
    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(source),
                "-o",
                str(tmp_path / "out.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "calculation = pao" in capsys.readouterr().err
